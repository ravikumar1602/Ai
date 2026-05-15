from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any, Dict, List

from loguru import logger


@dataclass(slots=True)
class DesktopAction:
    action: str
    payload: Dict[str, Any]


class DesktopControl:
    """
    Safe desktop control abstraction.
    Integrate pyautogui/win32 APIs as needed without changing callers.
    """

    async def execute(self, actions: List[DesktopAction]) -> Dict[str, Any]:
        history = []
        for action in actions:
            await asyncio.sleep(0.04)
            logger.info(f"Desktop action={action.action} payload={action.payload}")
            history.append({"action": action.action, "status": "ok"})
        return {"success": True, "message": "Desktop actions executed", "history": history}
