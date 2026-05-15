from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any, Dict, List

from loguru import logger


@dataclass(slots=True)
class BrowserAction:
    action: str
    target: str
    value: str | None = None


class BrowserAutomation:
    """
    Browser automation abstraction.
    Playwright integration can be dropped in behind the same API.
    """

    async def execute(self, actions: List[BrowserAction]) -> Dict[str, Any]:
        completed = []
        for action in actions:
            await asyncio.sleep(0.05)
            logger.info(f"Browser action {action.action} target={action.target}")
            completed.append({"action": action.action, "target": action.target, "ok": True})
        return {"success": True, "steps": completed, "message": "Browser workflow completed."}
