from __future__ import annotations

from agents.agent_base import BaseAgent
from agents.types import AgentResult, AgentTask, SharedBlackboard
from knowledge.world_knowledge import WorldKnowledge


class ResearchAgent(BaseAgent):
    name = "research_agent"
    capabilities = ["research", "investigate", "news", "internet", "report", "trend"]

    def __init__(self) -> None:
        self.world = WorldKnowledge()

    async def run(self, task: AgentTask, blackboard: SharedBlackboard) -> AgentResult:
        answer = self.world.answer(task.objective)
        return AgentResult(
            task_id=task.task_id,
            agent_name=self.name,
            success=True,
            output=answer,
            confidence=0.65,
        )
