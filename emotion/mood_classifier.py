from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


SUPPORTED_MOODS = [
    "happy",
    "sad",
    "stressed",
    "angry",
    "excited",
    "playful",
    "romantic/flirty",
    "focused",
    "tired",
    "emotional",
]


@dataclass(slots=True)
class MoodScore:
    mood: str
    score: float


class MoodClassifier:
    KEYWORDS: Dict[str, List[str]] = {
        "happy": ["happy", "great", "awesome", "glad", "good day"],
        "sad": ["sad", "down", "lonely", "cry", "upset"],
        "stressed": ["stress", "overwhelmed", "pressure", "anxious", "panic"],
        "angry": ["angry", "mad", "furious", "annoyed", "hate"],
        "excited": ["excited", "pumped", "can't wait", "thrilled"],
        "playful": ["joke", "fun", "play", "tease", "lol"],
        "romantic/flirty": ["love", "miss you", "flirt", "romantic", "date"],
        "focused": ["focus", "plan", "task", "deep work", "priority"],
        "tired": ["tired", "sleepy", "exhausted", "drained"],
        "emotional": ["emotional", "sensitive", "hurt", "heartbroken"],
    }

    def classify(self, text: str) -> List[MoodScore]:
        lowered = text.lower()
        scores: List[MoodScore] = []
        for mood, keys in self.KEYWORDS.items():
            score = 0.0
            for keyword in keys:
                if keyword in lowered:
                    score += 0.2
            if score:
                scores.append(MoodScore(mood=mood, score=min(score, 1.0)))

        if not scores:
            return [MoodScore(mood="focused", score=0.3)]

        return sorted(scores, key=lambda item: item.score, reverse=True)
