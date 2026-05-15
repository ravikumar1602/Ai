from __future__ import annotations

import asyncio
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, DefaultDict, Dict, List

from loguru import logger

EventCallback = Callable[["EventEnvelope"], Awaitable[None]]


@dataclass(slots=True)
class EventEnvelope:
    topic: str
    source: str
    payload: Dict[str, Any]
    ts: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class AsyncEventBus:
    """In-process async pub/sub bus for inter-agent communication."""

    def __init__(self) -> None:
        self._subscribers: DefaultDict[str, List[EventCallback]] = defaultdict(list)
        self._lock = asyncio.Lock()

    async def subscribe(self, topic: str, callback: EventCallback) -> None:
        async with self._lock:
            self._subscribers[topic].append(callback)
            logger.debug(f"Subscribed callback to topic={topic}")

    async def publish(self, event: EventEnvelope) -> None:
        subscribers = list(self._subscribers.get(event.topic, []))
        wildcard = list(self._subscribers.get("*", []))
        callbacks = subscribers + wildcard

        if not callbacks:
            return

        async def invoke(callback: EventCallback) -> None:
            try:
                await callback(event)
            except Exception as exc:
                logger.error(f"Event handler failure topic={event.topic}: {exc}")

        await asyncio.gather(*(invoke(cb) for cb in callbacks))

    async def publish_topic(self, topic: str, source: str, payload: Dict[str, Any]) -> None:
        await self.publish(EventEnvelope(topic=topic, source=source, payload=payload))
