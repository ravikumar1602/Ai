from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List


@dataclass(slots=True)
class AgentTask:
    task_id: str
    objective: str
    context: Dict[str, Any] = field(default_factory=dict)
    user_id: str = "owner"
    requested_agents: List[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass(slots=True)
class AgentResult:
    task_id: str
    agent_name: str
    success: bool
    output: str
    confidence: float
    evidence: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class SharedBlackboard:
    """Shared memory and communication bus for all agents."""

    def __init__(self) -> None:
        self._memory: Dict[str, Any] = {}
        self._streams: Dict[str, List[Dict[str, Any]]] = {}
        self._lock = asyncio.Lock()

    async def put(self, key: str, value: Any) -> None:
        async with self._lock:
            self._memory[key] = value

    async def get(self, key: str, default: Any = None) -> Any:
        async with self._lock:
            return self._memory.get(key, default)

    async def append_stream(self, topic: str, event: Dict[str, Any]) -> None:
        async with self._lock:
            self._streams.setdefault(topic, []).append(event)
            self._streams[topic] = self._streams[topic][-200:]

    async def stream(self, topic: str, limit: int = 50) -> List[Dict[str, Any]]:
        async with self._lock:
            return list(self._streams.get(topic, []))[-limit:]
