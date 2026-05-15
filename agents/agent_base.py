from __future__ import annotations

import asyncio
from typing import Dict, Iterable, List

from agents.types import AgentResult, AgentTask, SharedBlackboard


class BaseAgent:
    name: str = "base"
    capabilities: List[str] = []

    async def score(self, task: AgentTask) -> float:
        objective = task.objective.lower()
        points = 0.05
        for capability in self.capabilities:
            if capability in objective:
                points += 0.2
        return min(1.0, points)

    async def run(self, task: AgentTask, blackboard: SharedBlackboard) -> AgentResult:
        raise NotImplementedError

    async def emit(self, blackboard: SharedBlackboard, task_id: str, event_type: str, payload: Dict):
        await blackboard.append_stream(
            f"task:{task_id}",
            {"agent": self.name, "type": event_type, "payload": payload},
        )

    async def fan_in_text(self, results: Iterable[AgentResult]) -> str:
        sections = []
        for result in results:
            if result.success:
                sections.append(f"[{result.agent_name}] {result.output}")
        return "\n".join(sections)


async def bounded_gather(coros, limit: int = 4):
    semaphore = asyncio.Semaphore(limit)

    async def worker(coro):
        async with semaphore:
            return await coro

    return await asyncio.gather(*(worker(coro) for coro in coros), return_exceptions=True)
