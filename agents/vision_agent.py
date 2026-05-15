from __future__ import annotations

from agents.agent_base import BaseAgent
from agents.types import AgentResult, AgentTask, SharedBlackboard


class VisionAgent(BaseAgent):
    name = "vision_agent"
    capabilities = ["camera", "vision", "object", "face", "ocr", "gesture", "scene"]

    async def run(self, task: AgentTask, blackboard: SharedBlackboard) -> AgentResult:
        # Keeps surveillance integration lightweight while exposing route point.
        output = (
            "Vision analysis pipeline ready: object detection, face recognition, OCR, "
            "gesture cues, and scene summaries are available through surveillance services."
        )
        return AgentResult(
            task_id=task.task_id,
            agent_name=self.name,
            success=True,
            output=output,
            confidence=0.7,
        )
