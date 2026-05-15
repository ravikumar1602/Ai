from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List


@dataclass(slots=True)
class WakeWordEvent:
    phrase: str
    confidence: float


class WakeWordDetector:
    def __init__(self, wake_words: Iterable[str] | None = None) -> None:
        self.wake_words: List[str] = [word.lower().strip() for word in (wake_words or ["hey jarvis", "hey friday"])]

    def detect(self, transcript: str) -> WakeWordEvent | None:
        text = transcript.lower().strip()
        for wake_word in self.wake_words:
            if wake_word in text:
                return WakeWordEvent(phrase=wake_word, confidence=0.9)
        return None
