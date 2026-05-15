from __future__ import annotations

from agents.agent_base import BaseAgent
from agents.types import AgentResult, AgentTask, SharedBlackboard
from memory.jarvis_memory import JarvisMemory


class MemoryAgent(BaseAgent):
    name = "memory_agent"
    capabilities = ["remember", "memory", "preference", "history", "relationship"]

    def __init__(self) -> None:
        self.memory = JarvisMemory()

    async def run(self, task: AgentTask, blackboard: SharedBlackboard) -> AgentResult:
        objective = task.objective.lower()
        if "remember" in objective:
            self.memory.remember(task.objective, "user_request")
            return AgentResult(
                task_id=task.task_id,
                agent_name=self.name,
                success=True,
                output="Stored memory successfully.",
                confidence=0.95,
            )

        memories = self.memory.recall(task.objective, top_k=5)
        if memories:
            payload = "\n".join(memories)
            return AgentResult(
                task_id=task.task_id,
                agent_name=self.name,
                success=True,
                output=f"Recovered memory context:\n{payload}",
                confidence=0.72,
                evidence=memories,
            )
        return AgentResult(
            task_id=task.task_id,
            agent_name=self.name,
            success=True,
            output="No matching long-term memory found.",
            confidence=0.5,
        )
