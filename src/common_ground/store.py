"""Append-only JSON Lines store in ~/.common-ground (or $COMMON_GROUND_HOME)."""
from __future__ import annotations

import json
import os
import secrets
import sys
from datetime import datetime, timezone
from pathlib import Path

FILES = ("concepts", "evidence", "stuck")


def home() -> Path:
    path = Path(os.environ.get("COMMON_GROUND_HOME") or Path.home() / ".common-ground")
    path.mkdir(parents=True, exist_ok=True)
    return path


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _path(file: str) -> Path:
    if file not in FILES:
        raise ValueError(f"unknown store file: {file}")
    return home() / f"{file}.jsonl"


def append(file: str, record: dict) -> dict:
    path = _path(file)
    record = {"eid": secrets.token_hex(4), "at": now(), **record}
    line = json.dumps(record, ensure_ascii=False) + "\n"
    # If an earlier write was cut off mid-line, start on a fresh line so the
    # partial record can't swallow this one.
    if path.exists() and path.stat().st_size > 0:
        with open(path, "rb") as f:
            f.seek(-1, os.SEEK_END)
            if f.read(1) != b"\n":
                line = "\n" + line
    with open(path, "a", encoding="utf-8") as f:
        f.write(line)
    return record


def read(file: str) -> list[dict]:
    path = _path(file)
    if not path.exists():
        return []
    records = []
    with open(path, "rb") as f:
        for n, raw in enumerate(f, 1):
            if not raw.strip():
                continue
            try:
                record = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                record = None
            if isinstance(record, dict):
                records.append(record)
            else:
                print(f"common-ground: skipping unreadable line {n} in {path.name}", file=sys.stderr)
    return records
