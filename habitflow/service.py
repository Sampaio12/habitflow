"""Business logic layer."""
from __future__ import annotations

import os
from datetime import date

from .errors import DuplicateError, NotFoundError, ValidationError, ConfirmationRequiredError
from .models import new_habit, parse_date
from .storage import Storage


def get_today() -> date:
    override = os.environ.get("HABITFLOW_TODAY", "").strip()
    if override:
        return parse_date(override)
    return date.today()


class Service:
    def __init__(self, storage: Storage, today: date | None = None):
        self.storage = storage
        self.today = today if today is not None else get_today()
        self.habits = storage.load()

    def _save(self):
        self.storage.save(self.habits)

    def find(self, name):
        if not isinstance(name, str) or not name.strip():
            raise ValidationError("Habit name must not be empty")
        key = name.strip().lower()
        for h in self.habits:
            if h.name.lower() == key:
                return h
        raise NotFoundError(f"Habit not found: {name}")

    def create(self, name, description="", target_per_week=3, category="general", color=""):
        habit = new_habit(name, description, target_per_week, category, color,
                          created_at=self.today.isoformat())
        key = habit.name.lower()
        if any(h.name.lower() == key for h in self.habits):
            raise DuplicateError(f"Habit already exists: {habit.name}")
        self.habits.append(habit)
        self._save()
        return habit

    def list_habits(self, include_archived=False):
        return [h for h in self.habits if include_archived or not h.archived]

    def checkin(self, name, on=None):
        habit = self.find(name)
        if habit.archived:
            raise ValidationError(f"Habit is archived: {habit.name}")
        day = parse_date(on) if on else self.today
        if day > self.today:
            raise ValidationError(f"Cannot check in for a future date: {day.isoformat()} (today is {self.today.isoformat()})")
        iso = day.isoformat()
        if iso in habit.checkins:
            raise DuplicateError(f"Already checked in {habit.name} on {iso}")
        habit.checkins = sorted(set(habit.checkins) | {iso})
        self._save()
        return habit

    def uncheck(self, name, on=None):
        habit = self.find(name)
        day = parse_date(on) if on else self.today
        iso = day.isoformat()
        if iso not in habit.checkins:
            raise NotFoundError(f"No check-in for {habit.name} on {iso}")
        habit.checkins = [c for c in habit.checkins if c != iso]
        self._save()
        return habit

    def archive(self, name):
        habit = self.find(name)
        habit.archived = True
        self._save()
        return habit

    def unarchive(self, name):
        habit = self.find(name)
        habit.archived = False
        self._save()
        return habit

    def delete(self, name, confirmed=False):
        if not confirmed:
            raise ConfirmationRequiredError(
                "Delete requires explicit confirmation: pass --yes")
        habit = self.find(name)
        self.habits = [h for h in self.habits if h.id != habit.id]
        self._save()
        return habit

    def replace_all(self, habits):
        """Used by import after full validation."""
        self.habits = list(habits)
        self._save()
