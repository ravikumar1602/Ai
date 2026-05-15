from __future__ import annotations

import asyncio
from typing import Dict

from agents.orchestrator import AgentOrchestrator


class MasterAgent:
    """
    High-level controller for the new multi-agent ecosystem.
    """

    def __init__(self) -> None:
        self.orchestrator = AgentOrchestrator()

    async def execute(self, objective: str, context: Dict | None = None) -> Dict:
        result = await self.orchestrator.route(objective=objective, context=context or {})
        summary = await self.orchestrator.summarize(result)
        result["summary"] = summary
        return result

    def execute_sync(self, objective: str, context: Dict | None = None) -> Dict:
        return asyncio.run(self.execute(objective, context))
