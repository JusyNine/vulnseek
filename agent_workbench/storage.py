"""Small SQLite store for runs and their audit events."""

import json
import sqlite3
from pathlib import Path
from typing import Any, Optional


class RunStore:
    def __init__(self, path: str = "vulnseek.db"):
        self.connection = sqlite3.connect(Path(path), check_same_thread=False)
        self.connection.execute("CREATE TABLE IF NOT EXISTS runs (id INTEGER PRIMARY KEY, prompt TEXT NOT NULL, status TEXT NOT NULL, answer TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
        self.connection.execute("CREATE TABLE IF NOT EXISTS events (run_id INTEGER NOT NULL, event TEXT NOT NULL, payload TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
        self.connection.commit()

    def start(self, prompt: str) -> int:
        cursor = self.connection.execute("INSERT INTO runs(prompt, status) VALUES (?, 'running')", (prompt,))
        self.connection.commit()
        return int(cursor.lastrowid)

    def event(self, run_id: int, payload: dict[str, Any]) -> None:
        self.connection.execute("INSERT INTO events(run_id, event, payload) VALUES (?, ?, ?)", (run_id, payload.get("event", "unknown"), json.dumps(payload, ensure_ascii=False)))
        self.connection.commit()

    def finish(self, run_id: int, status: str, answer: Optional[str] = None) -> None:
        self.connection.execute("UPDATE runs SET status=?, answer=? WHERE id=?", (status, answer, run_id))
        self.connection.commit()

    def list_runs(self) -> list[dict[str, Any]]:
        rows = self.connection.execute("SELECT id, prompt, status, answer, created_at FROM runs ORDER BY id DESC").fetchall()
        return [dict(zip(("id", "prompt", "status", "answer", "created_at"), row)) for row in rows]

    def events(self, run_id: int) -> list[dict[str, Any]]:
        rows = self.connection.execute("SELECT payload FROM events WHERE run_id=? ORDER BY rowid", (run_id,)).fetchall()
        return [json.loads(row[0]) for row in rows]
