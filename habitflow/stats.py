"""Statistics: streaks, weekly progress, summaries. Exact counting only."""
from __future__ import annotations

from datetime import date, timedelta

WEEKDAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def _dates(habit):
    return sorted(date.fromisoformat(c) for c in habit.checkins)


def current_streak(habit, today: date) -> int:
    days = set(_dates(habit))
    if not days:
        return 0
    # Streak is alive if last check-in is today or yesterday.
    cursor = today if today in days else today - timedelta(days=1)
    if cursor not in days:
        return 0
    streak = 0
    while cursor in days:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def longest_streak(habit) -> int:
    days = _dates(habit)
    if not days:
        return 0
    best = run = 1
    for prev, cur in zip(days, days[1:]):
        if (cur - prev).days == 1:
            run += 1
        else:
            run = 1
        best = max(best, run)
    return best


def week_bounds(today: date):
    monday = today - timedelta(days=today.weekday())
    return monday, monday + timedelta(days=6)


def weekly_progress(habit, today: date):
    monday, sunday = week_bounds(today)
    count = sum(1 for d in _dates(habit) if monday <= d <= sunday)
    target = habit.target_per_week
    percent = round(count * 100 / target) if target else 0
    if percent > 100:
        percent = 100
    return {"week_start": monday.isoformat(), "week_end": sunday.isoformat(),
            "done": count, "target": target, "percent": percent, "met": count >= target}


def completion_rate(habit, start: date, end: date) -> dict:
    """Expected check-ins pro-rated from weekly target over the inclusive period."""
    if end < start:
        return {"checkins": 0, "expected": 0, "percent": 0}
    days = (end - start).days + 1
    # expected = target * days / 7, kept as integer arithmetic via round-half-even on rational
    expected_num = habit.target_per_week * days
    expected = expected_num // 7 + (1 if expected_num % 7 * 2 > 7 else 0)
    if expected == 0:
        expected = 1 if days > 0 else 0
    count = sum(1 for d in _dates(habit) if start <= d <= end)
    percent = round(count * 100 / expected) if expected else 0
    if percent > 100:
        percent = 100
    return {"checkins": count, "expected": expected, "percent": percent,
            "period_start": start.isoformat(), "period_end": end.isoformat()}


def best_weekday(habits):
    counts = [0] * 7
    total = 0
    for h in habits:
        for d in _dates(h):
            counts[d.weekday()] += 1
            total += 1
    if total == 0:
        return None
    idx = max(range(7), key=lambda i: counts[i])
    return {"weekday": WEEKDAY_NAMES[idx], "count": counts[idx]}


def habit_stats(habit, today: date, period_days: int = 30):
    start = today - timedelta(days=period_days - 1)
    rate = completion_rate(habit, start, today)
    return {
        "name": habit.name, "category": habit.category, "archived": habit.archived,
        "total_checkins": len(habit.checkins),
        "current_streak": current_streak(habit, today),
        "longest_streak": longest_streak(habit),
        "weekly": weekly_progress(habit, today),
        "completion_rate_period": rate,
        "period_days": period_days,
    }


def summary(habits, today: date, period_days: int = 30):
    total = sum(len(h.checkins) for h in habits)
    per_habit = [habit_stats(h, today, period_days) for h in habits]
    by_category = {}
    for h in habits:
        entry = by_category.setdefault(h.category, {"habits": 0, "checkins": 0})
        entry["habits"] += 1
        entry["checkins"] += len(h.checkins)
    return {
        "habits": len(habits), "total_checkins": total,
        "per_habit": per_habit,
        "by_category": dict(sorted(by_category.items())),
        "best_weekday": best_weekday(habits),
    }
