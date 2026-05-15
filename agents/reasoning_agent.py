from __future__ import annotations

from agents.agent_base import BaseAgent
from agents.types import AgentResult, AgentTask, SharedBlackboard
from core.model_router import ModelRequest, MultiProviderModelRouter


class ReasoningAgent(BaseAgent):
    name = "reasoning_agent"
    capabilities = ["reason", "analyze", "explain", "strategy", "decision"]

    def __init__(self) -> None:
        self.router = MultiProviderModelRouter()

    async def score(self, task: AgentTask) -> float:
        base = await super().score(task)
        if len(task.objective.split()) > 12:
            base += 0.2
        return min(1.0, base)

    async def run(self, task: AgentTask, blackboard: SharedBlackboard) -> AgentResult:
        await self.emit(blackboard, task.task_id, "thinking", {"step": "reasoning_start"})
        prompt = (
            "Perform deep reasoning with explicit assumptions and concise conclusion.\n"
            f"Objective: {task.objective}\n"
            f"Context: {task.context}\n"
        )
        response = await self.router.complete(
            ModelRequest(
                prompt=prompt,
                system_prompt="You are a strategic reasoning engine for JARVIS.",
            )
        )
        return AgentResult(
            task_id=task.task_id,
            agent_name=self.name,
            success=True,
            output=response.content,
            confidence=0.78,
            metadata={"provider": response.provider, "model": response.model, "latency_ms": response.latency_ms},
        )
