from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, List


@dataclass(slots=True)
class ThinkingEvent:
    stage: str
    detail: str
    ts: str


class ThinkingStream:
    def __init__(self) -> None:
        self._events: Dict[str, List[ThinkingEvent]] = {}
        self._lock = asyncio.Lock()

    async def emit(self, task_id: str, stage: str, detail: str) -> None:
        event = ThinkingEvent(
            stage=stage,
            detail=detail,
            ts=datetime.now(timezone.utc).isoformat(),
        )
        async with self._lock:
            self._events.setdefault(task_id, []).append(event)
            self._events[task_id] = self._events[task_id][-250:]

    async def list_events(self, task_id: str, limit: int = 100) -> List[Dict]:
        async with self._lock:
            rows = self._events.get(task_id, [])[-limit:]
        return [{"stage": row.stage, "detail": row.detail, "ts": row.ts} for row in rows]
