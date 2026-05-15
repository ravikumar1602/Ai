from __future__ import annotations

import asyncio
import json
import sqlite3
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Deque, Dict, List

from loguru import logger

try:
    import redis  # type: ignore
except Exception:
    redis = None

try:
    from qdrant_client import QdrantClient  # type: ignore
except Exception:
    QdrantClient = None

from core.world_model import WorldModel, WorldEntity
from memory.postgres_store import PostgresStore
from memory.redis_cache import RedisMemoryCache


@dataclass(slots=True)
class MemoryRecord:
    text: str
    category: str
    user_id: str = "owner"
    metadata: Dict[str, Any] | None = None


class MemoryFabric:
    """
    Unified memory stack:
    - Short-term: in-process deque
    - Session cache: Redis (optional)
    - Long-term/episodic/semantic: sqlite fallback with optional Postgres mirror
    - Vector: Qdrant (optional)
    - Graph: WorldModel + Neo4j (optional via graph modules)
    """

    def __init__(
        self,
        base_dir: Path = Path("C:/JARVIS/memory"),
        short_term_limit: int = 100,
        redis_url: str | None = None,
        qdrant_url: str | None = None,
        postgres_dsn: str | None = None,
    ) -> None:
        self.base_dir = base_dir
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.short_term: Deque[Dict[str, Any]] = deque(maxlen=short_term_limit)
        self.sqlite_path = self.base_dir / "memory_fabric.db"
        self.world_model = WorldModel(db_path=self.base_dir / "world_model.db")
        self.redis_client = self._init_redis(redis_url)
        self.redis_cache = RedisMemoryCache(redis_url) if redis_url else None
        self.postgres_store = PostgresStore(postgres_dsn) if postgres_dsn else None
        self.qdrant_client = self._init_qdrant(qdrant_url)
        self._init_sqlite()

    def _init_redis(self, redis_url: str | None):
        if redis is None or not redis_url:
            return None
        try:
            client = redis.from_url(redis_url, decode_responses=True)
            client.ping()
            return client
        except Exception as exc:
            logger.warning(f"Redis unavailable: {exc}")
            return None

    def _init_qdrant(self, qdrant_url: str | None):
        if QdrantClient is None or not qdrant_url:
            return None
        try:
            return QdrantClient(url=qdrant_url, timeout=2.5)
        except Exception as exc:
            logger.warning(f"Qdrant unavailable: {exc}")
            return None

    def _init_sqlite(self) -> None:
        conn = sqlite3.connect(self.sqlite_path)
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS memory_records(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                category TEXT NOT NULL,
                text TEXT NOT NULL,
                metadata TEXT NOT NULL,
                ts TEXT NOT NULL
            )
            """
        )
        conn.commit()
        conn.close()

    def remember(self, record: MemoryRecord) -> None:
        ts = datetime.now(timezone.utc).isoformat()
        payload = {
            "user_id": record.user_id,
            "category": record.category,
            "text": record.text,
            "metadata": record.metadata or {},
            "ts": ts,
        }
        self.short_term.append(payload)

        conn = sqlite3.connect(self.sqlite_path)
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO memory_records(user_id, category, text, metadata, ts)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                record.user_id,
                record.category,
                record.text,
                json.dumps(record.metadata or {}),
                ts,
            ),
        )
        conn.commit()
        conn.close()

        if self.redis_client is not None:
            key = f"jarvis:memory:{record.user_id}:recent"
            self.redis_client.lpush(key, json.dumps(payload))
            self.redis_client.ltrim(key, 0, 200)
        if self.redis_cache is not None:
            self.redis_cache.push_event(f"jarvis:memory:{record.user_id}:events", payload)
        if self.postgres_store is not None and self.postgres_store.healthy():
            self.postgres_store.insert(
                user_id=record.user_id,
                category=record.category,
                content=record.text,
                metadata=record.metadata or {},
            )

        self._mirror_world_model(record)

    def recall(self, query: str, user_id: str = "owner", limit: int = 8) -> List[Dict[str, Any]]:
        query_lower = query.lower().strip()
        memory_hits = [
            item
            for item in reversed(self.short_term)
            if query_lower in item["text"].lower()
        ][:limit]
        if memory_hits:
            return memory_hits

        conn = sqlite3.connect(self.sqlite_path)
        cur = conn.cursor()
        like_pattern = f"%{query_lower}%"
        cur.execute(
            """
            SELECT category, text, metadata, ts
            FROM memory_records
            WHERE user_id = ? AND lower(text) LIKE ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (user_id, like_pattern, limit),
        )
        rows = cur.fetchall()
        conn.close()
        return [
            {
                "category": category,
                "text": text,
                "metadata": json.loads(metadata),
                "ts": ts,
            }
            for category, text, metadata, ts in rows
        ]

    def recent(self, limit: int = 20) -> List[Dict[str, Any]]:
        return list(self.short_term)[-limit:]

    def classify_and_store(self, text: str, user_id: str = "owner") -> None:
        category = "episodic"
        lowered = text.lower()
        if any(token in lowered for token in ["prefer", "favorite", "like", "dislike"]):
            category = "preferences"
        elif any(token in lowered for token in ["met", "event", "happened", "today"]):
            category = "events"
        elif any(token in lowered for token in ["feel", "mood", "sad", "happy", "stress"]):
            category = "emotional"
        elif any(token in lowered for token in ["project", "plan", "goal", "task"]):
            category = "semantic"

        self.remember(
            MemoryRecord(
                text=text,
                category=category,
                user_id=user_id,
            )
        )

    def _mirror_world_model(self, record: MemoryRecord) -> None:
        if record.category in {"preferences", "events", "emotional", "relationship"}:
            entity = WorldEntity(
                entity_id=f"user:{record.user_id}",
                entity_type="Person",
                name=record.user_id,
                attributes={"last_memory_category": record.category},
            )
            self.world_model.upsert_entity(entity)
            self.world_model.add_relationship(
                source_id=f"user:{record.user_id}",
                relation="HAS_MEMORY",
                target_id=f"memory:{hash(record.text)}",
                metadata={"category": record.category},
            )

    async def remember_async(self, record: MemoryRecord) -> None:
        await asyncio.to_thread(self.remember, record)
