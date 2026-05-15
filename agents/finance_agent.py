from __future__ import annotations

from agents.agent_base import BaseAgent
from agents.types import AgentResult, AgentTask, SharedBlackboard


class FinanceAgent(BaseAgent):
    name = "finance_agent"
    capabilities = ["finance", "stock", "portfolio", "market", "budget", "valuation"]

    async def run(self, task: AgentTask, blackboard: SharedBlackboard) -> AgentResult:
        objective = task.objective.lower()
        if "risk" in objective:
            output = "Finance risk review: diversify positions, cap single-asset exposure, and set downside alerts."
            confidence = 0.62
        elif "budget" in objective:
            output = "Budget policy: classify fixed vs variable spend, set monthly envelopes, and trigger threshold notifications."
            confidence = 0.68
        else:
            output = "Finance agent completed a high-level market reasoning pass. Integrate live feeds for exact numbers."
            confidence = 0.55
        return AgentResult(
            task_id=task.task_id,
            agent_name=self.name,
            success=True,
            output=output,
            confidence=confidence,
        )
