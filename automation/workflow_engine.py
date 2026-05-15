from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List


@dataclass(slots=True)
class WorkflowStep:
    step_id: str
    action_type: str
    description: str
    params: Dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class WorkflowPlan:
    workflow_id: str
    objective: str
    steps: List[WorkflowStep]
    created_at: str


class WorkflowEngine:
    def build_plan(self, objective: str, context: Dict[str, Any] | None = None) -> WorkflowPlan:
        context = context or {}
        workflow_id = hashlib.md5(objective.encode("utf-8")).hexdigest()[:12]
        lowered = objective.lower()
        steps: List[WorkflowStep] = []

        if "email" in lowered:
            steps.append(WorkflowStep(step_id=f"{workflow_id}-1", action_type="browser", description="Open webmail portal"))
            steps.append(WorkflowStep(step_id=f"{workflow_id}-2", action_type="browser", description="Compose message", params=context))
        if "report" in lowered:
            steps.append(WorkflowStep(step_id=f"{workflow_id}-3", action_type="desktop", description="Generate local report", params=context))
        if not steps:
            steps.append(WorkflowStep(step_id=f"{workflow_id}-0", action_type="desktop", description="Execute generic task", params=context))

        return WorkflowPlan(
            workflow_id=workflow_id,
            objective=objective,
            steps=steps,
            created_at=datetime.now(timezone.utc).isoformat(),
        )
