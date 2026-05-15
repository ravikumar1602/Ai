from __future__ import annotations

from dataclasses import dataclass
from typing import Dict


@dataclass(slots=True)
class PersonalityState:
    style: str
    warmth: float
    directness: float
    humor: float
    empathy: float
    safety_strictness: float


class PersonalityEngine:
    """
    Dynamic personality selection with safety-aware behavior shaping.
    """

    def __init__(self) -> None:
        self.modes: Dict[str, PersonalityState] = {
            "jarvis": PersonalityState("jarvis", warmth=0.45, directness=0.95, humor=0.2, empathy=0.6, safety_strictness=0.9),
            "friday": PersonalityState("friday", warmth=0.8, directness=0.75, humor=0.5, empathy=0.85, safety_strictness=0.9),
            "edith": PersonalityState("edith", warmth=0.35, directness=0.95, humor=0.05, empathy=0.4, safety_strictness=0.97),
            "vision": PersonalityState("vision", warmth=0.7, directness=0.85, humor=0.1, empathy=0.9, safety_strictness=0.95),
            "companion": PersonalityState("companion", warmth=0.95, directness=0.6, humor=0.6, empathy=0.95, safety_strictness=0.92),
        }
        self.active_mode = "jarvis"

    def switch_mode(self, mode: str) -> PersonalityState:
        mode = mode.lower().strip()
        if mode in self.modes:
            self.active_mode = mode
        return self.modes[self.active_mode]

    def adapt_for_mood(self, mood: str) -> PersonalityState:
        state = self.modes[self.active_mode]
        if mood in {"sad", "stressed", "emotional", "tired"}:
            return PersonalityState(
                style=state.style,
                warmth=min(1.0, state.warmth + 0.2),
                directness=max(0.4, state.directness - 0.2),
                humor=max(0.05, state.humor - 0.1),
                empathy=min(1.0, state.empathy + 0.15),
                safety_strictness=state.safety_strictness,
            )
        if mood in {"angry"}:
            return PersonalityState(
                style=state.style,
                warmth=min(1.0, state.warmth + 0.1),
                directness=min(1.0, state.directness + 0.1),
                humor=0.05,
                empathy=min(1.0, state.empathy + 0.1),
                safety_strictness=min(1.0, state.safety_strictness + 0.05),
            )
        return state
