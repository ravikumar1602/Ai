from __future__ import annotations

import asyncio
import concurrent.futures
from typing import Dict

import requests
from loguru import logger

from core.model_router import ModelRequest, MultiProviderModelRouter
from core.runtime_config import load_runtime_settings
from emotion.emotion_detector import EmotionDetector
from emotion.personality_engine import PersonalityEngine
from emotion.relationship_memory import RelationshipMemory, RelationshipSignal
from emotion.tone_adapter import ToneAdapter
from knowledge.world_knowledge import WorldKnowledge
from memory.jarvis_memory import JarvisMemory

try:
    from agents.master_agent import MasterAgent
except Exception:
    MasterAgent = None


class JarvisCore:
    def __init__(self, config: Dict):
        self.config = config
        self.settings = load_runtime_settings()
        self.owner = config.get("jarvis", {}).get("owner_name", self.settings.owner_name)
        self.model = config.get("model", {}).get("name", self.settings.models.default_model)
        self.host = config.get("model", {}).get("host", self.settings.models.ollama_host)
        self.provider = config.get("model", {}).get("provider", self.settings.models.default_provider)

        self.memory = JarvisMemory()
        self.world_knowledge = WorldKnowledge(memory_callback=self.memory.remember)
        self.model_router = MultiProviderModelRouter(
            default_provider=self.provider,
            default_model=self.model,
            ollama_host=self.host,
        )

        self.emotion_detector = EmotionDetector()
        self.personality_engine = PersonalityEngine()
        self.tone_adapter = ToneAdapter()
        self.relationship_memory = RelationshipMemory()
        self.master_agent = MasterAgent() if MasterAgent is not None else None

        self.system_prompt = (
            "You are JARVIS, a high-reliability multilingual AI operating system.\n"
            "Rules:\n"
            "- Match user language and style naturally.\n"
            "- Use memory context and citations when available.\n"
            "- Stay factual, safe, and concise.\n"
            "- If uncertain, state uncertainty and propose verification.\n"
        )

    # ---------------------------------

    def check_ollama(self) -> bool:
        try:
            requests.get(self.host, timeout=2)
            return True
        except Exception:
            logger.error("Ollama server unreachable")
            return False

    # ---------------------------------

    def ask_model(self, message: str) -> str:
        try:
            self.memory.detect_personal_facts(message)
            self.memory.classify_and_store(message, category_hint="conversation") if hasattr(self.memory, "classify_and_store") else None

            emotion = self.emotion_detector.detect(message)
            persona = self.personality_engine.adapt_for_mood(emotion.dominant_mood)
            tone = self.tone_adapter.build_tone_frame(emotion.dominant_mood, persona)

            self.relationship_memory.add_event(
                RelationshipSignal(
                    user_id="owner",
                    mood=emotion.dominant_mood,
                    summary=message[:240],
                    metadata={"confidence": emotion.confidence, "secondary": emotion.secondary_moods},
                )
            )

            # For broad research tasks, escalate to multi-agent path.
            if self.master_agent and self._is_agentic_query(message):
                orchestration = self.master_agent.execute_sync(message, context={"mode": "direct_query"})
                summary = orchestration.get("summary", "")
                if summary.strip():
                    self.memory.add_conversation(message, summary)
                    self.memory.remember(
                        f"User asked: {message}\nAgent summary: {summary}",
                        "agentic_conversation",
                    )
                    return summary

            # Keep existing world-knowledge behavior for explicit web knowledge queries.
            if self._is_world_knowledge_query(message):
                answer = self.world_knowledge.answer(message)
                self.memory.add_conversation(message, answer)
                return answer

            context = self.memory.context_builder(message)
            tone_prompt = (
                f"Tone profile: {tone.prefix}; pacing={tone.pacing}. "
                f"{tone.lexical_guidance} Avoid: {tone.avoid}"
            )
            full_prompt = f"{context}\n\nUser: {message}"
            response = self._run_model_completion(
                ModelRequest(
                    prompt=full_prompt,
                    system_prompt=f"{self.system_prompt}\n{tone_prompt}",
                    model=self.model,
                    provider=self.provider,
                    temperature=0.35,
                    max_tokens=1200,
                )
            )
            reply = response.content.strip() or "Apologies Sir, I had trouble generating a response."

            self.memory.add_conversation(message, reply)
            self.memory.remember(
                f"User said: {message} | Jarvis replied: {reply}",
                "conversation",
            )
            return reply

        except Exception as exc:
            logger.error(f"Model error: {exc}")
            return "Apologies Sir, I encountered a processing error."

    # ---------------------------------

    def conversation_loop(self) -> None:
        print("\nJARVIS ready. Type 'exit' to shutdown.\n")
        while True:
            try:
                user_input = input("You: ")
                if user_input.lower() in ["exit", "quit"]:
                    print("JARVIS shutting down, Sir.")
                    break
                reply = self.ask_model(user_input)
                print(f"\nJARVIS: {reply}\n")
            except KeyboardInterrupt:
                print("\nShutdown requested.")
                break
            except Exception as exc:
                logger.exception(exc)

    # ---------------------------------

    def start(self) -> None:
        logger.info("Starting JARVIS core")
        if not self.check_ollama():
            logger.warning("Running in fallback mode")
        self.conversation_loop()

    # ---------------------------------

    @staticmethod
    def _is_world_knowledge_query(message: str) -> bool:
        lowered = message.lower()
        tokens = ["what", "who", "when", "where", "why", "how", "latest", "news", "today", "history"]
        return any(token in lowered for token in tokens)

    @staticmethod
    def _is_agentic_query(message: str) -> bool:
        lowered = message.lower()
        markers = [
            "analyze",
            "plan",
            "compare",
            "strategy",
            "research",
            "automate",
            "build",
            "multi-step",
            "project",
        ]
        return any(marker in lowered for marker in markers)

    def _run_model_completion(self, request: ModelRequest):
        async def _call():
            return await self.model_router.complete(request)

        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(_call())

        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(lambda: asyncio.run(_call()))
            return future.result(timeout=90)
