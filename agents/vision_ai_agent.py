from __future__ import annotations

from agents.agent_base import BaseAgent
from agents.types import AgentResult, AgentTask, SharedBlackboard


class VisionAIAgent(BaseAgent):
    name = "vision_ai_agent"
    capabilities = ["multimodal", "screen understanding", "ocr", "visual reasoning"]

    async def run(self, task: AgentTask, blackboard: SharedBlackboard) -> AgentResult:
        output = (
            "Vision-AI reasoning layer ready for frame-level interpretation, OCR extraction, "
            "and UI/screen semantic parsing."
        )
        return AgentResult(
            task_id=task.task_id,
            agent_name=self.name,
            success=True,
            output=output,
            confidence=0.69,
        )
