from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from emotion.mood_classifier import MoodClassifier, MoodScore


@dataclass(slots=True)
class EmotionProfile:
    dominant_mood: str
    intensity: float
    secondary_moods: List[str]
    confidence: float
    signals: Dict[str, float]


class EmotionDetector:
    def __init__(self) -> None:
        self.classifier = MoodClassifier()

    def detect(self, text: str) -> EmotionProfile:
        scores: List[MoodScore] = self.classifier.classify(text)
        dominant = scores[0]
        secondary = [item.mood for item in scores[1:4]]
        signals = {item.mood: item.score for item in scores}
        confidence = min(1.0, dominant.score + 0.15)
        return EmotionProfile(
            dominant_mood=dominant.mood,
            intensity=dominant.score,
            secondary_moods=secondary,
            confidence=confidence,
            signals=signals,
        )
