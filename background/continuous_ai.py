from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List

from loguru import logger


@dataclass(slots=True)
class BackgroundSignal:
    source: str
    level: str
    message: str
    metadata: Dict[str, Any]
    ts: str


class ContinuousBackgroundAI:
    def __init__(self, notify_callback: Callable[[str], None] | None = None) -> None:
        self.notify = notify_callback
        self._running = False
        self._signals: List[BackgroundSignal] = []

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        await asyncio.gather(
            self._monitor_news(),
            self._monitor_stocks(),
            self._monitor_devices(),
        )

    async def stop(self) -> None:
        self._running = False

    async def _monitor_news(self) -> None:
        while self._running:
            await self._record("news", "info", "News monitor heartbeat", {})
            await asyncio.sleep(120)

    async def _monitor_stocks(self) -> None:
        while self._running:
            await self._record("stocks", "info", "Market monitor heartbeat", {})
            await asyncio.sleep(90)

    async def _monitor_devices(self) -> None:
        while self._running:
            await self._record("devices", "info", "Device monitor heartbeat", {})
            await asyncio.sleep(60)

    async def _record(self, source: str, level: str, message: str, metadata: Dict[str, Any]) -> None:
        signal = BackgroundSignal(
            source=source,
            level=level,
            message=message,
            metadata=metadata,
            ts=datetime.now(timezone.utc).isoformat(),
        )
        self._signals.append(signal)
        self._signals = self._signals[-500:]
        logger.info(f"[background:{source}] {message}")
        if self.notify is not None and level in {"warning", "critical"}:
            self.notify(message)

    def recent(self, limit: int = 100) -> List[Dict[str, Any]]:
        return [
            {
                "source": item.source,
                "level": item.level,
                "message": item.message,
                "metadata": item.metadata,
                "ts": item.ts,
            }
            for item in self._signals[-limit:]
        ]
