from __future__ import annotations

from agents.agent_base import BaseAgent
from agents.types import AgentResult, AgentTask, SharedBlackboard

try:
    from automation.task_executor import TaskExecutor
except Exception:
    TaskExecutor = None


class AutomationAgent(BaseAgent):
    name = "automation_agent"
    capabilities = ["automate", "workflow", "browser", "desktop", "schedule", "execute"]

    def __init__(self) -> None:
        self.executor = TaskExecutor() if TaskExecutor is not None else None

    async def run(self, task: AgentTask, blackboard: SharedBlackboard) -> AgentResult:
        if self.executor is None:
            return AgentResult(
                task_id=task.task_id,
                agent_name=self.name,
                success=False,
                output="Automation executor unavailable.",
                confidence=0.1,
            )
        result = await self.executor.execute_objective(task.objective, task.context)
        return AgentResult(
            task_id=task.task_id,
            agent_name=self.name,
            success=result.get("success", False),
            output=result.get("message", "Automation complete."),
            confidence=float(result.get("confidence", 0.5)),
            metadata=result,
        )
