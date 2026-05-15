from __future__ import annotations

from agents.agent_base import BaseAgent
from agents.types import AgentResult, AgentTask, SharedBlackboard


class FridayAgent(BaseAgent):
    name = "friday_agent"
    capabilities = ["companion", "support", "tone", "conversation", "coach"]

    async def run(self, task: AgentTask, blackboard: SharedBlackboard) -> AgentResult:
        output = (
            "FRIDAY conversational mode active: empathetic phrasing, concise guidance, "
            "and supportive follow-through prepared."
        )
        return AgentResult(
            task_id=task.task_id,
            agent_name=self.name,
            success=True,
            output=output,
            confidence=0.74,
        )
