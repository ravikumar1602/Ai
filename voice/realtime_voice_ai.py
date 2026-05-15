from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any, AsyncGenerator, Dict

from emotion.emotional_voice import EmotionalVoiceAdapter
from voice.wake_word_detector import WakeWordDetector


@dataclass(slots=True)
class RealtimeTurn:
    transcript: str
    response: str
    mood: str
    interrupted: bool = False


class RealtimeVoiceAI:
    """
    Realtime voice orchestration facade.
    Integrates wake words, STT/TTS providers, and interruption handling.
    """

    def __init__(self) -> None:
        self.detector = WakeWordDetector(["hey jarvis", "hey friday"])
        self.voice_style = EmotionalVoiceAdapter()
        self._interrupt = asyncio.Event()

    def interrupt(self) -> None:
        self._interrupt.set()

    def clear_interrupt(self) -> None:
        self._interrupt.clear()

    async def stream_stt(self, audio_frames: AsyncGenerator[bytes, None]) -> AsyncGenerator[str, None]:
        # Placeholder streaming STT contract; swap with Deepgram/OpenAI realtime stream adapters.
        async for _frame in audio_frames:
            if self._interrupt.is_set():
                break
            await asyncio.sleep(0.01)
            yield ""

    async def synthesize(self, text: str, mood: str = "focused") -> Dict[str, Any]:
        style = self.voice_style.style_for_mood(mood)
        return {
            "audio": b"",
            "codec": "pcm16",
            "voice_style": {
                "rate": style.rate,
                "pitch": style.pitch,
                "gain": style.gain,
                "tag": style.style_tag,
            },
            "text": text,
        }
