from __future__ import annotations

from agents.agent_base import BaseAgent
from agents.types import AgentResult, AgentTask, SharedBlackboard

try:
    from coder.jarvis_coder import JarvisCoder
except Exception:
    JarvisCoder = None


class CodingAgent(BaseAgent):
    name = "coding_agent"
    capabilities = ["code", "build", "debug", "review", "test", "refactor", "implement"]

    def __init__(self) -> None:
        self.coder = None
        if JarvisCoder is not None:
            try:
                self.coder = JarvisCoder(speak_callback=None, memory_callback=None)
            except Exception:
                self.coder = None

    async def run(self, task: AgentTask, blackboard: SharedBlackboard) -> AgentResult:
        if self.coder is None:
            return AgentResult(
                task_id=task.task_id,
                agent_name=self.name,
                success=False,
                output="Coder subsystem unavailable.",
                confidence=0.1,
            )

        try:
            self.coder.handle(task.objective)
            return AgentResult(
                task_id=task.task_id,
                agent_name=self.name,
                success=True,
                output="Coding task delegated to coder subsystem.",
                confidence=0.85,
            )
        except Exception as exc:
            return AgentResult(
                task_id=task.task_id,
                agent_name=self.name,
                success=False,
                output=f"Coding task failed: {exc}",
                confidence=0.2,
            )
