# Examples

`sample-data.json` is a valid HabitFlow data file (schema version 1) with two
habits. Try it without touching your real data:

```bash
export HABITFLOW_TODAY=2026-12-30
python3 -m habitflow --file /tmp/demo.json import examples/sample-data.json
python3 -m habitflow --file /tmp/demo.json list
python3 -m habitflow --file /tmp/demo.json stats
python3 -m habitflow --file /tmp/demo.json export --format md
python3 -m habitflow --file /tmp/demo.json export --format html --output report.html
python3 -m habitflow --file /tmp/demo.json export --format csv
```

See `docs/demo-output.txt` for the real captured output of a scripted demo.
