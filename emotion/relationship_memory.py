from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List


@dataclass(slots=True)
class RelationshipSignal:
    user_id: str
    mood: str
    summary: str
    metadata: Dict[str, Any]


class RelationshipMemory:
    def __init__(self, db_path: Path = Path("C:/JARVIS/memory/relationship_memory.db")) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS relationship_events(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                mood TEXT NOT NULL,
                summary TEXT NOT NULL,
                metadata TEXT NOT NULL,
                ts TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()
        conn.close()

    def add_event(self, signal: RelationshipSignal) -> None:
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO relationship_events(user_id, mood, summary, metadata)
            VALUES (?, ?, ?, ?)
            """,
            (signal.user_id, signal.mood, signal.summary, json.dumps(signal.metadata)),
        )
        conn.commit()
        conn.close()

    def recent_events(self, user_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute(
            """
            SELECT mood, summary, metadata, ts
            FROM relationship_events
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (user_id, limit),
        )
        rows = cur.fetchall()
        conn.close()
        return [
            {
                "mood": mood,
                "summary": summary,
                "metadata": json.loads(metadata),
                "ts": ts,
            }
            for mood, summary, metadata, ts in rows
        ]
