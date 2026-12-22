"""SQLite persistence: one row per run, with its full record (S9)."""
from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    status TEXT NOT NULL,          -- running | complete | failed
    stage TEXT NOT NULL,           -- queued | advocates | judges | done
    done INTEGER NOT NULL DEFAULT 0,
    total INTEGER NOT NULL DEFAULT 0,
    charge_sheet TEXT NOT NULL,
    model TEXT,
    result_json TEXT
)
"""


class Store:
    def __init__(self, path: str | Path):
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        with self._lock:
            self._conn.execute(_SCHEMA)
            self._conn.commit()

    def create(self, charge_sheet: str) -> str:
        run_id = uuid.uuid4().hex[:12]
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._lock:
            self._conn.execute(
                "INSERT INTO runs (id, created_at, status, stage, charge_sheet) VALUES (?, ?, 'running', 'queued', ?)",
                (run_id, now, charge_sheet),
            )
            self._conn.commit()
        return run_id

    def progress(self, run_id: str, stage: str, done: int, total: int) -> None:
        with self._lock:
            self._conn.execute("UPDATE runs SET stage=?, done=?, total=? WHERE id=?", (stage, done, total, run_id))
            self._conn.commit()

    def finish(self, run_id: str, status: str, model: str, result: dict[str, Any]) -> None:
        with self._lock:
            self._conn.execute(
                "UPDATE runs SET status=?, stage='done', model=?, result_json=? WHERE id=?",
                (status, model, json.dumps(result, ensure_ascii=False), run_id),
            )
            self._conn.commit()

    def get(self, run_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
        if row is None:
            return None
        d = dict(row)
        d["result"] = json.loads(d.pop("result_json")) if d.get("result_json") else None
        return d
