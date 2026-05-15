from __future__ import annotations

import asyncio
import hashlib
from dataclasses import asdict, dataclass
from typing import Dict, List, Sequence

from loguru import logger

from agents.agent_base import BaseAgent, bounded_gather
from agents.automation_agent import AutomationAgent
from agents.coding_agent import CodingAgent
from agents.edith_agent import EdithAgent
from agents.finance_agent import FinanceAgent
from agents.friday_agent import FridayAgent
from agents.memory_agent import MemoryAgent
from agents.planning_agent import PlanningAgent
from agents.reasoning_agent import ReasoningAgent
from agents.research_agent import ResearchAgent
from agents.retrieval_agent import RetrievalAgent
from agents.types import AgentResult, AgentTask, SharedBlackboard
from agents.ultron_agent import UltronAgent
from agents.verification_agent import VerificationAgent
from agents.vision_agent import VisionAgent
from agents.vision_ai_agent import VisionAIAgent


@dataclass(slots=True)
class OrchestrationDecision:
    selected_agents: List[str]
    rationale: str
    parallel_groups: List[List[str]]


class AgentOrchestrator:
    """
    Multi-agent runtime:
    - dynamic routing
    - shared memory/blackboard
    - parallel specialist execution
    - verification and reflection
    """

    def __init__(self) -> None:
        self.blackboard = SharedBlackboard()
        self.agents: Dict[str, BaseAgent] = {
            "planning_agent": PlanningAgent(),
            "reasoning_agent": ReasoningAgent(),
            "retrieval_agent": RetrievalAgent(),
            "memory_agent": MemoryAgent(),
            "verification_agent": VerificationAgent(),
            "vision_agent": VisionAgent(),
            "coding_agent": CodingAgent(),
            "research_agent": ResearchAgent(),
            "finance_agent": FinanceAgent(),
            "automation_agent": AutomationAgent(),
            "edith_agent": EdithAgent(),
            "friday_agent": FridayAgent(),
            "ultron_agent": UltronAgent(),
            "vision_ai_agent": VisionAIAgent(),
        }

    async def route(self, objective: str, context: Dict | None = None) -> Dict:
        task = AgentTask(
            task_id=hashlib.md5(objective.encode("utf-8")).hexdigest()[:12],
            objective=objective,
            context=context or {},
        )
        plan = await self._build_plan(task)
        await self.blackboard.append_stream(
            f"task:{task.task_id}",
            {"agent": "orchestrator", "type": "plan", "payload": {"selected_agents": plan.selected_agents}},
        )
        results = await self._execute_plan(task, plan)
        verification = await self._verify(task, results)
        reflection = await self._reflect(task, results, verification)

        return {
            "task_id": task.task_id,
            "objective": objective,
            "selected_agents": plan.selected_agents,
            "results": [asdict(result) for result in results],
            "verification": asdict(verification),
            "reflection": reflection,
            "timeline": await self.blackboard.stream(f"task:{task.task_id}", limit=120),
        }

    async def _build_plan(self, task: AgentTask) -> OrchestrationDecision:
        scores = []
        for agent_name, agent in self.agents.items():
            if agent_name == "verification_agent":
                continue
            score = await agent.score(task)
            scores.append((agent_name, score))
        scores.sort(key=lambda item: item[1], reverse=True)
        selected = [name for name, score in scores if score >= 0.2][:5]
        if "planning_agent" not in selected:
            selected.insert(0, "planning_agent")
        if "reasoning_agent" not in selected:
            selected.append("reasoning_agent")

        parallel_groups = []
        if selected:
            # First group: planning + memory context
            group1 = [name for name in selected if name in {"planning_agent", "memory_agent"}]
            group2 = [name for name in selected if name not in group1]
            if group1:
                parallel_groups.append(group1)
            if group2:
                parallel_groups.append(group2)

        rationale = "Dynamic capability scoring with mandatory planning/reasoning anchors."
        return OrchestrationDecision(selected_agents=selected, rationale=rationale, parallel_groups=parallel_groups)

    async def _execute_plan(self, task: AgentTask, decision: OrchestrationDecision) -> List[AgentResult]:
        results: List[AgentResult] = []
        for group in decision.parallel_groups:
            coros = [self.agents[name].run(task, self.blackboard) for name in group]
            completed = await bounded_gather(coros, limit=4)
            for item in completed:
                if isinstance(item, Exception):
                    logger.error(f"Agent execution failure: {item}")
                    continue
                results.append(item)
                await self.blackboard.append_stream(
                    f"task:{task.task_id}",
                    {
                        "agent": "orchestrator",
                        "type": "result",
                        "payload": {"agent": item.agent_name, "success": item.success, "confidence": item.confidence},
                    },
                )
        return results

    async def _verify(self, task: AgentTask, results: Sequence[AgentResult]) -> AgentResult:
        verifier = self.agents["verification_agent"]
        if not isinstance(verifier, VerificationAgent):
            raise RuntimeError("verification agent misconfigured")
        return await verifier.verify_outputs(task, results)

    async def _reflect(self, task: AgentTask, results: Sequence[AgentResult], verification: AgentResult) -> Dict:
        success_count = sum(1 for item in results if item.success)
        avg_conf = sum(item.confidence for item in results) / max(1, len(results))
        needs_retry = verification.confidence < 0.2
        reflection = {
            "success_count": success_count,
            "total_agents": len(results),
            "avg_confidence": round(avg_conf, 4),
            "verification_confidence": verification.confidence,
            "needs_retry": needs_retry,
            "next_action": "fallback_single_agent_reasoning" if needs_retry else "deliver_response",
        }
        await self.blackboard.put(f"reflection:{task.task_id}", reflection)
        return reflection

    async def summarize(self, orchestration_result: Dict) -> str:
        results = orchestration_result.get("results", [])
        lines = []
        for row in results:
            if row.get("success"):
                lines.append(f"[{row.get('agent_name')}] {row.get('output')}")
        if not lines:
            return "I could not produce a reliable answer from the current agent graph."
        return "\n\n".join(lines)

    def route_sync(self, objective: str, context: Dict | None = None) -> Dict:
        return asyncio.run(self.route(objective=objective, context=context))
