from __future__ import annotations

import re
from typing import Iterable

from agents.agent_base import BaseAgent
from agents.types import AgentResult, AgentTask, SharedBlackboard


class VerificationAgent(BaseAgent):
    name = "verification_agent"
    capabilities = ["verify", "fact-check", "confidence", "accuracy", "hallucination"]

    async def verify_outputs(self, task: AgentTask, outputs: Iterable[AgentResult]) -> AgentResult:
        claims_text = "\n".join(result.output for result in outputs if result.success)
        evidence_pool = "\n".join(
            evidence for result in outputs for evidence in result.evidence
        )
        claim_tokens = set(re.findall(r"[a-zA-Z0-9]{5,}", claims_text.lower()))
        overlap = sum(1 for token in claim_tokens if token in evidence_pool.lower())
        confidence = overlap / max(1, len(claim_tokens))
        flags = []
        if confidence < 0.2:
            flags.append("weak_evidence_alignment")
        if confidence < 0.1:
            flags.append("high_hallucination_risk")

        output = "Verification passed." if not flags else f"Verification flags: {', '.join(flags)}"
        return AgentResult(
            task_id=task.task_id,
            agent_name=self.name,
            success=True,
            output=output,
            confidence=max(0.1, min(0.99, confidence)),
            evidence=list(flags),
            metadata={"token_overlap": overlap, "token_count": len(claim_tokens)},
        )

    async def run(self, task: AgentTask, blackboard: SharedBlackboard) -> AgentResult:
        return AgentResult(
            task_id=task.task_id,
            agent_name=self.name,
            success=True,
            output="Verification agent standby. Use verify_outputs for aggregation workflows.",
            confidence=0.7,
        )
