"""Data models and validation."""
from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field, asdict
from datetime import date

from .errors import ValidationError

MAX_NAME = 80
MAX_DESCRIPTION = 500
MAX_CATEGORY = 50
MAX_COLOR = 30
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def parse_date(value: str) -> date:
    if not isinstance(value, str) or not _DATE_RE.match(value):
        raise ValidationError(f"Invalid date {value!r}: expected YYYY-MM-DD")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValidationError(f"Invalid calendar date: {value}") from None


def validate_name(name):
    if not isinstance(name, str) or not name.strip():
        raise ValidationError("Habit name must not be empty")
    name = name.strip()
    if len(name) > MAX_NAME:
        raise ValidationError(f"Habit name too long (max {MAX_NAME} characters)")
    return name


def validate_text(value, field_name, max_len, allow_empty=True):
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValidationError(f"{field_name} must be a string")
    value = value.strip()
    if not allow_empty and not value:
        raise ValidationError(f"{field_name} must not be empty")
    if len(value) > max_len:
        raise ValidationError(f"{field_name} too long (max {max_len} characters)")
    return value


def validate_target(value):
    # bool is subclass of int — reject it explicitly
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError("Target frequency must be an integer between 1 and 7")
    if value < 1 or value > 7:
        raise ValidationError("Target frequency must be between 1 and 7 per week")
    return value


@dataclass
class Habit:
    id: str
    name: str
    description: str = ""
    target_per_week: int = 3
    category: str = "general"
    color: str = ""
    created_at: str = ""
    archived: bool = False
    checkins: list = field(default_factory=list)

    def to_dict(self):
        d = asdict(self)
        d["checkins"] = sorted(set(self.checkins))
        return d

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict):
            raise ValidationError("Habit entry must be an object")
        required = {"id", "name"}
        missing = required - set(data)
        if missing:
            raise ValidationError(f"Habit entry missing fields: {sorted(missing)}")
        if not isinstance(data["id"], str) or not data["id"]:
            raise ValidationError("Habit id must be a non-empty string")
        name = validate_name(data["name"])
        description = validate_text(data.get("description", ""), "description", MAX_DESCRIPTION)
        target = validate_target(data.get("target_per_week", 3))
        category = validate_text(data.get("category", "general"), "category", MAX_CATEGORY, allow_empty=False)
        color = validate_text(data.get("color", ""), "color", MAX_COLOR)
        created_at = data.get("created_at", "")
        if created_at:
            parse_date(created_at)
        archived = data.get("archived", False)
        if not isinstance(archived, bool):
            raise ValidationError("archived must be a boolean")
        checkins = data.get("checkins", [])
        if not isinstance(checkins, list):
            raise ValidationError("checkins must be a list")
        seen = set()
        for c in checkins:
            parse_date(c)
            if c in seen:
                raise ValidationError(f"Duplicate check-in date in habit {name}: {c}")
            seen.add(c)
        return cls(
            id=data["id"], name=name, description=description,
            target_per_week=target, category=category, color=color,
            created_at=created_at, archived=archived, checkins=sorted(seen),
        )


def new_habit(name, description="", target_per_week=3, category="general", color="", created_at=""):
    return Habit(
        id=uuid.uuid4().hex[:12],
        name=validate_name(name),
        description=validate_text(description, "description", MAX_DESCRIPTION),
        target_per_week=validate_target(target_per_week),
        category=validate_text(category or "general", "category", MAX_CATEGORY, allow_empty=False),
        color=validate_text(color, "color", MAX_COLOR),
        created_at=created_at,
        archived=False,
        checkins=[],
    )
