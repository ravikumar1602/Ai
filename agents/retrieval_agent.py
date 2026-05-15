from __future__ import annotations

from agents.agent_base import BaseAgent
from agents.types import AgentResult, AgentTask, SharedBlackboard

try:
    from memory.rag_system import get_rag_system
except Exception:
    get_rag_system = None


class RetrievalAgent(BaseAgent):
    name = "retrieval_agent"
    capabilities = ["document", "source", "reference", "retrieve", "citation", "knowledge"]

    def __init__(self) -> None:
        self.rag = get_rag_system() if get_rag_system else None

    async def score(self, task: AgentTask) -> float:
        score = await super().score(task)
        if "who" in task.objective.lower() or "what" in task.objective.lower():
            score += 0.12
        return min(1.0, score)

    async def run(self, task: AgentTask, blackboard: SharedBlackboard) -> AgentResult:
        if self.rag is None:
            return AgentResult(
                task_id=task.task_id,
                agent_name=self.name,
                success=False,
                output="RAG engine unavailable.",
                confidence=0.1,
            )

        await self.emit(blackboard, task.task_id, "retrieval", {"status": "started"})
        result = self.rag.rag_answer(task.objective)
        await self.emit(
            blackboard,
            task.task_id,
            "retrieval",
            {"status": "done", "sources": result.get("sources", [])},
        )
        return AgentResult(
            task_id=task.task_id,
            agent_name=self.name,
            success=True,
            output=result.get("answer", ""),
            confidence=float(result.get("confidence", 0.4)),
            evidence=result.get("sources", []),
            metadata={"citations": result.get("citations", [])},
        )
