from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class VoiceStyle:
    rate: int
    pitch: float
    gain: float
    style_tag: str


class EmotionalVoiceAdapter:
    """
    Provides emotional TTS hints that can be consumed by pyttsx3,
    ElevenLabs, or other engines.
    """

    def style_for_mood(self, mood: str) -> VoiceStyle:
        mood = mood.lower()
        if mood in {"sad", "tired", "emotional"}:
            return VoiceStyle(rate=155, pitch=0.9, gain=0.9, style_tag="gentle")
        if mood in {"angry", "stressed"}:
            return VoiceStyle(rate=165, pitch=0.95, gain=1.0, style_tag="steady")
        if mood in {"excited", "playful"}:
            return VoiceStyle(rate=190, pitch=1.08, gain=1.05, style_tag="bright")
        if mood in {"romantic/flirty"}:
            return VoiceStyle(rate=170, pitch=1.02, gain=0.95, style_tag="warm")
        return VoiceStyle(rate=175, pitch=1.0, gain=1.0, style_tag="neutral")
