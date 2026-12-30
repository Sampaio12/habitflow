"""Command-line interface. Exit codes: 0 success, 1 domain error, 2 usage error."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from . import __version__
from .errors import HabitFlowError
from .exporters import export_csv, export_html, export_json, export_markdown, import_json
from .service import Service, get_today
from .stats import habit_stats, summary as stats_summary
from .storage import Storage


def default_file():
    env = os.environ.get("HABITFLOW_FILE", "").strip()
    if env:
        return env
    return str(Path.home() / ".habitflow.json")


def build_parser():
    p = argparse.ArgumentParser(prog="habitflow", description="HabitFlow — local-first habit tracker (offline, private).")
    p.add_argument("--version", action="version", version=f"habitflow {__version__}")
    p.add_argument("--file", default=None, help="Data file (default: $HABITFLOW_FILE or ~/.habitflow.json)")
    sub = p.add_subparsers(dest="command")

    a = sub.add_parser("add", help="Create a habit")
    a.add_argument("name")
    a.add_argument("--description", default="")
    a.add_argument("--target", type=int, default=3, help="Target per week 1-7")
    a.add_argument("--category", default="general")
    a.add_argument("--color", default="")

    li = sub.add_parser("list", help="List habits")
    li.add_argument("--include-archived", action="store_true")

    sh = sub.add_parser("show", help="Show habit detail")
    sh.add_argument("name")

    ci = sub.add_parser("checkin", help="Check in a habit")
    ci.add_argument("name")
    ci.add_argument("--date", default=None, help="YYYY-MM-DD (default today)")

    uc = sub.add_parser("uncheck", help="Remove a check-in")
    uc.add_argument("name")
    uc.add_argument("--date", default=None)

    ar = sub.add_parser("archive", help="Archive a habit")
    ar.add_argument("name")
    un = sub.add_parser("unarchive", help="Unarchive a habit")
    un.add_argument("name")

    de = sub.add_parser("delete", help="Delete a habit (requires --yes)")
    de.add_argument("name")
    de.add_argument("--yes", action="store_true", help="Confirm deletion")

    st = sub.add_parser("stats", help="Show statistics")
    st.add_argument("name", nargs="?", default=None)
    st.add_argument("--include-archived", action="store_true")
    st.add_argument("--days", type=int, default=30)

    ex = sub.add_parser("export", help="Export data")
    ex.add_argument("--format", choices=["json", "csv", "md", "html"], default="json")
    ex.add_argument("--output", default=None)
    ex.add_argument("--include-archived", action="store_true")

    im = sub.add_parser("import", help="Import JSON (all-or-nothing, replaces current data)")
    im.add_argument("path")
    return p


def _fmt_habit(h, today):
    from .stats import weekly_progress, current_streak, longest_streak
    w = weekly_progress(h, today)
    return (f"{h.name} [{h.category}] target {h.target_per_week}/week | "
            f"check-ins {len(h.checkins)} | streak {current_streak(h, today)} "
            f"(longest {longest_streak(h)}) | week {w['done']}/{w['target']} ({w['percent']}%)"
            + (" | archived" if h.archived else ""))


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help(sys.stderr)
        return 2
    if getattr(args, "days", 30) is not None and getattr(args, "days", 30) <= 0:
        print("error: --days must be positive", file=sys.stderr)
        return 2
    try:
        today = get_today()
        storage = Storage(args.file or default_file())
        svc = Service(storage, today=today)

        if args.command == "add":
            h = svc.create(args.name, args.description, args.target, args.category, args.color)
            print(f"Created habit: {h.name} (target {h.target_per_week}/week, category {h.category})")
        elif args.command == "list":
            habits = svc.list_habits(include_archived=args.include_archived)
            if not habits:
                print("No habits.")
            for h in habits:
                print(_fmt_habit(h, today))
        elif args.command == "show":
            h = svc.find(args.name)
            print(_fmt_habit(h, today))
            if h.description:
                print(f"Description: {h.description}")
            print(f"Created: {h.created_at or '-'}")
            print(f"Check-ins: {', '.join(h.checkins) if h.checkins else '-'}")
        elif args.command == "checkin":
            h = svc.checkin(args.name, args.date)
            day = args.date or today.isoformat()
            print(f"Checked in: {h.name} on {day}")
        elif args.command == "uncheck":
            h = svc.uncheck(args.name, args.date)
            day = args.date or today.isoformat()
            print(f"Removed check-in: {h.name} on {day}")
        elif args.command == "archive":
            h = svc.archive(args.name)
            print(f"Archived: {h.name}")
        elif args.command == "unarchive":
            h = svc.unarchive(args.name)
            print(f"Unarchived: {h.name}")
        elif args.command == "delete":
            h = svc.delete(args.name, confirmed=args.yes)
            print(f"Deleted: {h.name}")
        elif args.command == "stats":
            if args.name:
                s = habit_stats(svc.find(args.name), today, args.days)
                print(json.dumps(s, indent=2))
            else:
                habits = svc.list_habits(include_archived=args.include_archived)
                s = stats_summary(habits, today, args.days)
                print(f"Habits: {s['habits']}")
                print(f"Total check-ins: {s['total_checkins']}")
                if s["best_weekday"]:
                    print(f"Best day of week: {s['best_weekday']['weekday']} ({s['best_weekday']['count']})")
                for cat, v in s["by_category"].items():
                    print(f"Category {cat}: {v['habits']} habit(s), {v['checkins']} check-in(s)")
                for ps in s["per_habit"]:
                    print(f"- {ps['name']}: {ps['total_checkins']} check-ins, streak {ps['current_streak']}/{ps['longest_streak']}, "
                          f"week {ps['weekly']['done']}/{ps['weekly']['target']} ({ps['weekly']['percent']}%), "
                          f"completion {ps['completion_rate_period']['percent']}% ({args.days}d)")
        elif args.command == "export":
            habits = svc.list_habits(include_archived=args.include_archived)
            # export should include archived habits' data when explicitly requested; default export all stored?
            # Keep documented behaviour: export respects --include-archived, but JSON export defaults to all for backup.
            if args.format == "json" and not args.include_archived:
                habits = svc.habits
            content = {"json": export_json, "csv": export_csv}.get(args.format)
            if args.format == "json":
                text = export_json(habits)
            elif args.format == "csv":
                text = export_csv(habits)
            elif args.format == "md":
                text = export_markdown(habits, today)
            else:
                text = export_html(habits, today)
            if args.output:
                Path(args.output).write_text(text, encoding="utf-8")
                print(f"Exported to {args.output}")
            else:
                print(text, end="" if text.endswith("\n") else "\n")
        elif args.command == "import":
            text = Path(args.path).read_text(encoding="utf-8")
            habits = import_json(text)
            svc.replace_all(habits)
            print(f"Imported {len(habits)} habit(s)")
        else:  # pragma: no cover
            parser.print_help(sys.stderr)
            return 2
        return 0
    except HabitFlowError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except FileNotFoundError as exc:
        print(f"error: file not found: {exc.filename or exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
