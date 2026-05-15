from __future__ import annotations

from typing import Any, Dict, List

from automation.browser_automation import BrowserAction, BrowserAutomation
from automation.desktop_control import DesktopAction, DesktopControl
from automation.workflow_engine import WorkflowEngine


class TaskExecutor:
    def __init__(self) -> None:
        self.workflow_engine = WorkflowEngine()
        self.browser = BrowserAutomation()
        self.desktop = DesktopControl()

    async def execute_objective(self, objective: str, context: Dict[str, Any] | None = None) -> Dict[str, Any]:
        plan = self.workflow_engine.build_plan(objective, context)
        outputs: List[Dict[str, Any]] = []
        for step in plan.steps:
            if step.action_type == "browser":
                result = await self.browser.execute([BrowserAction(action="navigate", target=step.description, value=str(step.params))])
            else:
                result = await self.desktop.execute([DesktopAction(action="run", payload={"description": step.description, **step.params})])
            outputs.append({"step": step.step_id, "action_type": step.action_type, "result": result})

        success = all(item["result"].get("success", False) for item in outputs)
        confidence = 0.82 if success else 0.3
        return {
            "success": success,
            "confidence": confidence,
            "workflow_id": plan.workflow_id,
            "steps_executed": len(outputs),
            "outputs": outputs,
            "message": "Workflow executed successfully." if success else "Workflow completed with failures.",
        }
