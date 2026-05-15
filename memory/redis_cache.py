from __future__ import annotations

import json
from typing import Any, Dict, List

from loguru import logger

try:
    import redis  # type: ignore
except Exception:
    redis = None


class RedisMemoryCache:
    def __init__(self, redis_url: str) -> None:
        self.client = None
        if redis is None:
            logger.warning("redis package unavailable.")
            return
        try:
            self.client = redis.from_url(redis_url, decode_responses=True)
            self.client.ping()
        except Exception as exc:
            logger.warning(f"Redis init failed: {exc}")
            self.client = None

    def push_event(self, key: str, payload: Dict[str, Any], max_items: int = 250) -> None:
        if self.client is None:
            return
        self.client.lpush(key, json.dumps(payload))
        self.client.ltrim(key, 0, max_items)

    def recent(self, key: str, limit: int = 20) -> List[Dict[str, Any]]:
        if self.client is None:
            return []
        rows = self.client.lrange(key, 0, max(0, limit - 1))
        out = []
        for row in rows:
            try:
                out.append(json.loads(row))
            except Exception:
                continue
        return out
