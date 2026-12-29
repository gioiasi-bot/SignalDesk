"""SQLite-backed, canonical decision and simulation event logs."""

import json
from contextlib import closing
from pathlib import Path
import sqlite3
from typing import Any


class DecisionLogger:
    def __init__(self, database_path: str | Path) -> None:
        self.database_path = str(database_path)
        path = Path(self.database_path)
        if self.database_path != ":memory:":
            path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as connection:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS decisions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    event TEXT NOT NULL,
                    payload TEXT NOT NULL
                )"""
            )
            connection.commit()

    def record(self, timestamp: str, event: str, payload: dict[str, Any]) -> None:
        canonical_payload = json.dumps(
            payload, sort_keys=True, separators=(",", ":"), allow_nan=False
        )
        with closing(self._connect()) as connection:
            with connection:
                connection.execute(
                    "INSERT INTO decisions (timestamp, event, payload) VALUES (?, ?, ?)",
                    (timestamp, event, canonical_payload),
                )

    def list(self, limit: int = 100) -> list[dict[str, Any]]:
        if not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        with closing(self._connect()) as connection:
            rows = connection.execute(
                "SELECT id, timestamp, event, payload FROM decisions ORDER BY id LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {
                "id": row[0],
                "timestamp": row[1],
                "event": row[2],
                "payload": json.loads(row[3]),
            }
            for row in rows
        ]

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.database_path)
