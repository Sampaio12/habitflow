# HabitFlow

![Demo](assets/demo.svg)

**Local-first habit tracker CLI in pure Python — zero dependencies, fully offline, your data never leaves your machine.**

Version **1.0.0** · Python 3.10+ · MIT License

## What it is / Who it is for

HabitFlow is for individuals who want to build habits without accounts, clouds,
subscriptions or tracking. Coaches, students, remote workers and anyone who
prefers a terminal (or wants data they can script) get streaks, weekly targets
and honest statistics in a single JSON file they own.

## Install (one command)

```bash
pip install -e .
```

That provides the `habitflow` command. No dependencies are installed — the
standard library is all it uses. Without installing, run `python3 -m habitflow`
from the project folder.

## Usage (real output, captured 2026-12-30 demo)

Set a data file with `--file` or `HABITFLOW_FILE`. For deterministic demos and
tests, `HABITFLOW_TODAY=YYYY-MM-DD` overrides "today" everywhere it is used.

```console
$ export HABITFLOW_TODAY=2026-12-30
$ habitflow --file demo.json add "Read" --description "Read 20 pages" --target 5 --category learning
Created habit: Read (target 5/week, category learning)
$ habitflow --file demo.json checkin "Read" --date 2026-12-30
Checked in: Read on 2026-12-30
$ habitflow --file demo.json list
Read [learning] target 5/week | check-ins 3 | streak 3 (longest 3) | week 3/5 (60%)
Exercise [health] target 4/week | check-ins 2 | streak 1 (longest 1) | week 2/4 (50%)
Meditate [health] target 3/week | check-ins 1 | streak 1 (longest 1) | week 1/3 (33%)
$ habitflow --file demo.json stats
Habits: 3
Total check-ins: 6
Best day of week: Wednesday (3)
Category health: 2 habit(s), 3 check-in(s)
Category learning: 1 habit(s), 3 check-in(s)
- Read: 3 check-ins, streak 3/3, week 3/5 (60%), completion 14% (30d)
```

The full scripted demo is in [`docs/demo-output.txt`](docs/demo-output.txt).

### Commands

| Command | Description |
|---|---|
| `add NAME [--description D] [--target 1-7] [--category C] [--color COLOR]` | Create a habit (names unique, case-insensitive) |
| `list [--include-archived]` | List active habits with streaks and week progress |
| `show NAME` | Habit detail and all check-in dates |
| `checkin NAME [--date YYYY-MM-DD]` | Check in (default today; future dates rejected; duplicates rejected) |
| `uncheck NAME [--date YYYY-MM-DD]` | Remove a check-in |
| `archive NAME` / `unarchive NAME` | Archive (excluded from lists/stats by default) / restore |
| `delete NAME --yes` | Delete — the explicit `--yes` flag is required |
| `stats [NAME] [--days N] [--include-archived]` | Totals, per-habit/per-category stats, best weekday |
| `export [--format json\|csv\|md\|html] [--output FILE] [--include-archived]` | Export; JSON export includes archived habits (backup use) |
| `import FILE` | Import JSON, all-or-nothing validated, replaces current data |

Exit codes: **0** success, **1** domain error (friendly message on stderr),
**2** usage error.

### Rules worth knowing

- Check-ins for **future dates are rejected**; real calendar dates only
  (`2026-02-29` is invalid, `2024-02-29` is valid).
- A streak is consecutive calendar days with a check-in; it stays alive if the
  last check-in was today or yesterday. Weekly progress uses the Mon–Sun week.
- Completion rate (default 30-day window): check-ins ÷ expected check-ins
  (weekly target pro-rated over the window), capped at 100%, integer-rounded.

## Architecture

```
habitflow/
  errors.py     domain exceptions
  models.py     Habit dataclass + validation (dates, names, targets)
  storage.py    atomic JSON save (temp file + os.replace), .bak backup, corruption guard
  service.py    business logic (CRUD, check-in, archive, delete)
  stats.py      streaks, weekly progress, completion rate, summaries
  exporters.py  JSON / CSV / Markdown / HTML export, validated JSON import
  cli.py        argparse CLI, exit codes 0/1/2
tests/          unittest suite (64 tests)
examples/       sample data file + commands
docs/           real captured demo output
assets/         demo.svg rendered from the real demo output
```

**Storage safety:** saves write a temp file and atomically replace the data
file, copying the previous good file to `<file>.bak` first. If the data file
is corrupt JSON or has the wrong shape, HabitFlow raises a clear error and
**never overwrites or deletes the corrupt file**.

**Export safety:** CSV cells starting with `=`, `+`, `-` or `@` are prefixed
with `'` (spreadsheet formula-injection protection). HTML reports escape all
user text. JSON import validates *everything* first — one invalid entry and
nothing is imported.

## Data format

```json
{"version": 1, "habits": [{"id": "a1b2c3d4e5f6", "name": "Read",
"description": "Read 20 pages", "target_per_week": 5, "category": "learning",
"color": "blue", "created_at": "2026-12-01", "archived": false,
"checkins": ["2026-12-28", "2026-12-29"]}]}
```

Configuration is documented in `config.example.json` (CLI flags and the
`HABITFLOW_FILE` / `HABITFLOW_TODAY` environment variables; there is no config
file to load).

## Tests

```bash
python3 -m unittest discover -s tests -v
```

64 tests, all passing — see [`TESTES.md`](TESTES.md) for the full matrix.

## Contributing

Issues and pull requests are welcome. Keep the zero-dependency rule, add a
test for every behaviour change, and run the full suite before submitting.

## License

MIT — © 2026 Marcelo Sampaio Rego. See [`LICENSE`](LICENSE).

---

## Português (resumo)

O HabitFlow é um rastreador de hábitos local e offline, em Python puro (sem
dependências): crie hábitos com meta semanal, faça check-in, acompanhe
sequências (streaks), progresso da semana e estatísticas, e exporte para
JSON/CSV/Markdown/HTML. Os dados ficam num único arquivo JSON seu, com escrita
atômica, backup `.bak` e proteção contra corrupção. Instalação: `pip install -e .`
Uso e exemplos completos estão na seção em inglês acima e em
[`README.pt-BR.md`](README.pt-BR.md).
