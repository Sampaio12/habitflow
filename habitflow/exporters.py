"""Export (JSON/CSV/Markdown/HTML) and validated JSON import."""
from __future__ import annotations

import csv
import html
import io
import json

from .errors import ValidationError
from .models import Habit
from .stats import summary as stats_summary, habit_stats
from .storage import SCHEMA_VERSION, validate_data_shape


def export_json(habits) -> str:
    data = {"version": SCHEMA_VERSION, "habits": [h.to_dict() for h in habits]}
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def _safe_cell(value: str) -> str:
    value = "" if value is None else str(value)
    if value and value[0] in "=+-@":
        return "'" + value
    # Also guard leading whitespace + formula char
    stripped = value.lstrip()
    if stripped and stripped[0] in "=+-@" and len(stripped) != len(value):
        return "'" + value
    return value


def export_csv(habits) -> str:
    out = io.StringIO(newline="")
    writer = csv.writer(out)
    writer.writerow(["name", "description", "category", "color", "target_per_week",
                     "created_at", "archived", "checkin_date"])
    for h in habits:
        if h.checkins:
            for c in sorted(h.checkins):
                writer.writerow([_safe_cell(h.name), _safe_cell(h.description),
                                 _safe_cell(h.category), _safe_cell(h.color),
                                 h.target_per_week, h.created_at, str(h.archived).lower(), c])
        else:
            writer.writerow([_safe_cell(h.name), _safe_cell(h.description),
                             _safe_cell(h.category), _safe_cell(h.color),
                             h.target_per_week, h.created_at, str(h.archived).lower(), ""])
    return out.getvalue()


def export_markdown(habits, today) -> str:
    s = stats_summary(habits, today)
    lines = ["# HabitFlow Report", "", f"Generated: {today.isoformat()}",
             f"Habits: {s['habits']}  ", f"Total check-ins: {s['total_checkins']}", ""]
    if s["best_weekday"]:
        lines.append(f"Best day of week: {s['best_weekday']['weekday']} ({s['best_weekday']['count']} check-ins)")
        lines.append("")
    lines += ["| Habit | Category | Check-ins | Current streak | Longest streak | Week progress |",
              "|---|---|---:|---:|---:|---|"]
    for ps in s["per_habit"]:
        w = ps["weekly"]
        lines.append(f"| {ps['name']} | {ps['category']} | {ps['total_checkins']} | "
                     f"{ps['current_streak']} | {ps['longest_streak']} | {w['done']}/{w['target']} ({w['percent']}%) |")
    lines.append("")
    return "\n".join(lines)


def export_html(habits, today) -> str:
    s = stats_summary(habits, today)
    rows = []
    for ps in s["per_habit"]:
        w = ps["weekly"]
        rows.append(
            "<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}/{}</td></tr>".format(
                html.escape(ps["name"]), html.escape(ps["category"]), ps["total_checkins"],
                ps["current_streak"], ps["longest_streak"], w["done"], w["target"]))
    best = ""
    if s["best_weekday"]:
        best = f"<p>Best day of week: {html.escape(s['best_weekday']['weekday'])}</p>"
    return (
        "<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
        "<title>HabitFlow Report</title>"
        "<style>body{font-family:system-ui,sans-serif;margin:2rem}table{border-collapse:collapse}"
        "td,th{border:1px solid #ccc;padding:.4rem .6rem}</style></head><body>"
        "<h1>HabitFlow Report</h1>"
        f"<p>Generated: {html.escape(today.isoformat())}</p>"
        f"<p>Habits: {s['habits']} &middot; Total check-ins: {s['total_checkins']}</p>"
        f"{best}"
        "<table><thead><tr><th>Habit</th><th>Category</th><th>Check-ins</th>"
        "<th>Current streak</th><th>Longest streak</th><th>Week progress</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table></body></html>\n"
    )


def import_json(text: str):
    """All-or-nothing: validate everything before returning any habit."""
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise ValidationError(f"Import file is not valid JSON: {exc}") from exc
    try:
        return validate_data_shape(data)
    except Exception as exc:
        # validate_data_shape raises CorruptDataError for bad shape; for import surface as ValidationError
        raise ValidationError(f"Import validation failed, nothing imported: {exc}") from exc
