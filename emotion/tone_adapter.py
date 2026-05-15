from __future__ import annotations

from dataclasses import dataclass

from emotion.personality_engine import PersonalityState


@dataclass(slots=True)
class ToneFrame:
    prefix: str
    pacing: str
    lexical_guidance: str
    avoid: str


class ToneAdapter:
    def build_tone_frame(self, mood: str, personality: PersonalityState) -> ToneFrame:
        prefix = "Calm and precise"
        pacing = "medium"
        lexical_guidance = "Use clear operational language."
        avoid = "Avoid patronizing language."

        if mood in {"sad", "stressed", "tired", "emotional"}:
            prefix = "Warm, reassuring, and supportive"
            pacing = "slow"
            lexical_guidance = "Use gentle phrases, validate feelings, and offer structured next actions."
            avoid = "Avoid abrupt directives or sarcasm."
        elif mood == "angry":
            prefix = "Calm, de-escalating, and factual"
            pacing = "medium-slow"
            lexical_guidance = "Use concise grounding language and actionable options."
            avoid = "Avoid confrontational wording."
        elif mood in {"excited", "playful"}:
            prefix = "Energetic but focused"
            pacing = "fast"
            lexical_guidance = "Match enthusiasm, keep structure."
            avoid = "Avoid chaotic or vague responses."

        return ToneFrame(
            prefix=prefix,
            pacing=pacing,
            lexical_guidance=f"{lexical_guidance} Warmth={personality.warmth:.2f}, empathy={personality.empathy:.2f}.",
            avoid=avoid,
        )
