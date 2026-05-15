from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List

from loguru import logger


@dataclass(slots=True)
class WorldEntity:
    entity_id: str
    entity_type: str
    name: str
    attributes: Dict[str, Any]


class WorldModel:
    """
    Persistent world understanding layer:
    people, places, events, timelines, devices, and relationships.
    """

    def __init__(self, db_path: Path = Path("C:/JARVIS/memory/world_model.db")) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS entities(
                entity_id TEXT PRIMARY KEY,
                entity_type TEXT NOT NULL,
                name TEXT NOT NULL,
                attributes TEXT NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS relationships(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_id TEXT NOT NULL,
                relation TEXT NOT NULL,
                target_id TEXT NOT NULL,
                metadata TEXT NOT NULL,
                ts TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()
        conn.close()

    def upsert_entity(self, entity: WorldEntity) -> None:
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO entities(entity_id, entity_type, name, attributes)
            VALUES(?, ?, ?, ?)
            ON CONFLICT(entity_id) DO UPDATE SET
                entity_type=excluded.entity_type,
                name=excluded.name,
                attributes=excluded.attributes
            """,
            (entity.entity_id, entity.entity_type, entity.name, json.dumps(entity.attributes)),
        )
        conn.commit()
        conn.close()

    def add_relationship(
        self,
        source_id: str,
        relation: str,
        target_id: str,
        metadata: Dict[str, Any] | None = None,
    ) -> None:
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO relationships(source_id, relation, target_id, metadata) VALUES(?,?,?,?)",
            (source_id, relation, target_id, json.dumps(metadata or {})),
        )
        conn.commit()
        conn.close()

    def find_related(self, entity_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute(
            """
            SELECT source_id, relation, target_id, metadata, ts
            FROM relationships
            WHERE source_id = ? OR target_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (entity_id, entity_id, limit),
        )
        rows = cur.fetchall()
        conn.close()
        result = []
        for source_id, relation, target_id, metadata, ts in rows:
            result.append(
                {
                    "source_id": source_id,
                    "relation": relation,
                    "target_id": target_id,
                    "metadata": json.loads(metadata),
                    "ts": ts,
                }
            )
        return result

    def snapshot(self) -> Dict[str, int]:
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM entities")
        entity_count = int(cur.fetchone()[0])
        cur.execute("SELECT COUNT(*) FROM relationships")
        relation_count = int(cur.fetchone()[0])
        conn.close()
        logger.debug(f"World model snapshot entities={entity_count} relationships={relation_count}")
        return {"entities": entity_count, "relationships": relation_count}
