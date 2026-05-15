from __future__ import annotations

import hashlib
from typing import List

from agents.agent_base import BaseAgent
from agents.types import AgentResult, AgentTask, SharedBlackboard


class PlanningAgent(BaseAgent):
    name = "planning_agent"
    capabilities = ["plan", "roadmap", "workflow", "break down", "steps", "tasks"]

    async def decompose(self, objective: str) -> List[str]:
        sentence = objective.strip().rstrip(".")
        if " and " in sentence.lower():
            parts = [part.strip() for part in sentence.split(" and ") if part.strip()]
            if parts:
                return parts

        keywords = [
            "analyze requirements",
            "retrieve supporting evidence",
            "generate response draft",
            "verify factual grounding",
            "finalize and deliver answer",
        ]
        return [f"{sentence}: {step}" for step in keywords]

    async def run(self, task: AgentTask, blackboard: SharedBlackboard) -> AgentResult:
        steps = await self.decompose(task.objective)
        subtasks = [
            {
                "task_id": hashlib.md5(f"{task.task_id}:{idx}".encode("utf-8")).hexdigest()[:10],
                "objective": step,
            }
            for idx, step in enumerate(steps, start=1)
        ]
        await blackboard.put(f"plan:{task.task_id}", subtasks)
        output = "\n".join([f"{idx}. {step}" for idx, step in enumerate(steps, start=1)])
        return AgentResult(
            task_id=task.task_id,
            agent_name=self.name,
            success=True,
            output=output,
            confidence=0.82,
            metadata={"subtasks": subtasks},
        )
