"""JSON storage: atomic writes, .bak backup, corruption guard.

If the data file exists but is corrupt JSON or has the wrong shape,
load() raises CorruptDataError and the file is NEVER modified.
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path

from .errors import CorruptDataError
from .models import Habit

SCHEMA_VERSION = 1


def empty_data():
    return {"version": SCHEMA_VERSION, "habits": []}


def validate_data_shape(data):
    if not isinstance(data, dict):
        raise CorruptDataError("Data file has wrong shape: top level must be an object")
    if data.get("version") != SCHEMA_VERSION:
        raise CorruptDataError(f"Unsupported data version: {data.get('version')!r}")
    if not isinstance(data.get("habits"), list):
        raise CorruptDataError("Data file has wrong shape: 'habits' must be a list")
    # Validate every habit (raises ValidationError -> wrap as corrupt when loading)
    habits = []
    names = set()
    for entry in data["habits"]:
        try:
            h = Habit.from_dict(entry)
        except Exception as exc:
            raise CorruptDataError(f"Invalid habit entry in data file: {exc}") from exc
        key = h.name.lower()
        if key in names:
            raise CorruptDataError(f"Duplicate habit name in data file: {h.name}")
        names.add(key)
        habits.append(h)
    return habits


class Storage:
    def __init__(self, path):
        self.path = Path(path)

    def load(self):
        if not self.path.exists():
            return []
        raw = self.path.read_bytes()
        if not raw.strip():
            raise CorruptDataError(f"Data file is empty/corrupt: {self.path} (file left untouched)")
        try:
            data = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise CorruptDataError(
                f"Data file is corrupt JSON: {self.path} (file left untouched): {exc}"
            ) from exc
        return validate_data_shape(data)

    def save(self, habits):
        data = {"version": SCHEMA_VERSION, "habits": [h.to_dict() for h in habits]}
        text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # Backup previous good file before replacing it.
        if self.path.exists():
            try:
                # Only back up if previous content parses
                json.loads(self.path.read_text(encoding="utf-8"))
                shutil.copyfile(self.path, str(self.path) + ".bak")
            except Exception:
                pass  # never overwrite a corrupt file via save path either; load() guards earlier
        fd, tmp_name = tempfile.mkstemp(dir=str(self.path.parent), suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(text)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp_name, self.path)
        except BaseException:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
            raise
