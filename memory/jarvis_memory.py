from __future__ import annotations

import re
import os
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from loguru import logger

from memory.memory_fabric import MemoryFabric, MemoryRecord

try:
    from memory.rag_system import get_rag_system
except Exception:
    get_rag_system = None


@dataclass(slots=True)
class ConversationTurn:
    user: str
    assistant: str
    ts: str


class JarvisMemory:
    """
    Backward-compatible memory facade now backed by MemoryFabric + Hybrid RAG.
    """

    def __init__(self, base_dir: Path = Path("C:/JARVIS/memory")) -> None:
        self.base_dir = base_dir
        self.fabric = MemoryFabric(
            base_dir=base_dir,
            short_term_limit=120,
            redis_url=os.getenv("JARVIS_REDIS_URL"),
            qdrant_url=os.getenv("JARVIS_QDRANT_URL"),
            postgres_dsn=os.getenv("JARVIS_POSTGRES_DSN"),
        )
        self.conversation_buffer: deque[ConversationTurn] = deque(maxlen=80)
        self.rag_system = None
        if get_rag_system:
            try:
                self.rag_system = get_rag_system()
            except Exception as exc:
                logger.warning(f"RAG system unavailable in memory layer: {exc}")

    # ------------------------------------------------------
    # Legacy API
    # ------------------------------------------------------

    def remember(self, text: str, category: str = "conversation") -> None:
        try:
            self.fabric.remember(MemoryRecord(text=text, category=category))
        except Exception as exc:
            logger.error(f"Memory store error: {exc}")

    def recall(self, query: str, top_k: int = 3) -> List[str]:
        items: List[str] = []

        # 1) Hybrid RAG memory/doc retrieval
        if self.rag_system is not None:
            try:
                rag_results = self.rag_system.search(query, top_k=top_k)
                items.extend([row["text"] for row in rag_results if row.get("text")])
            except Exception as exc:
                logger.warning(f"RAG recall path failed: {exc}")

        # 2) Structured memory fallback
        if len(items) < top_k:
            structured = self.fabric.recall(query, limit=top_k)
            items.extend([row["text"] for row in structured if row.get("text")])

        # Deduplicate while preserving order
        out = []
        seen = set()
        for item in items:
            key = item.strip().lower()
            if key and key not in seen:
                out.append(item)
                seen.add(key)
            if len(out) >= top_k:
                break
        return out

    def forget(self, topic: str) -> None:
        # Compatibility path: mark user intent as tombstone memory.
        self.remember(f"Forget request for topic: {topic}", "forget_request")

    def add_conversation(self, user: str, jarvis: str) -> None:
        turn = ConversationTurn(
            user=user,
            assistant=jarvis,
            ts=datetime.now(timezone.utc).isoformat(),
        )
        self.conversation_buffer.append(turn)
        self.fabric.classify_and_store(f"User: {user}\nJarvis: {jarvis}", user_id="owner")
        if len(self.conversation_buffer) >= 75:
            self._summarize_old_conversations()

    def context_builder(self, query: str) -> str:
        sections: List[str] = []
        recent = list(self.conversation_buffer)[-7:]
        if recent:
            sections.append("=== Recent Conversation ===")
            for turn in recent:
                sections.append(f"User: {turn.user}")
                sections.append(f"Jarvis: {turn.assistant}")

        memories = self.recall(query, top_k=6)
        if memories:
            sections.append("\n=== Memory Recall ===")
            sections.extend(memories)

        if self.rag_system is not None:
            try:
                answer = self.rag_system.rag_answer(query)
                if answer.get("confidence", 0) >= 0.45:
                    sections.append("\n=== Hybrid RAG Context ===")
                    sections.append(answer.get("answer", ""))
                    citations = answer.get("citations", [])
                    if citations:
                        sections.append("Citations:")
                        for citation in citations[:5]:
                            sections.append(f"{citation['marker']} {citation['source']}")
            except Exception as exc:
                logger.warning(f"RAG context builder failed: {exc}")

        return "\n".join(sections)

    def detect_personal_facts(self, text: str) -> None:
        patterns = {
            "name": r"\bmy name is ([a-zA-Z ]+)",
            "live": r"\bi live in ([a-zA-Z ]+)",
            "work": r"\bi work at ([a-zA-Z0-9 .,&-]+)",
            "preference": r"\bi (?:like|prefer) ([a-zA-Z0-9 ,.-]+)",
        }
        lowered = text.lower()
        for fact_type, pattern in patterns.items():
            match = re.search(pattern, lowered)
            if match:
                value = match.group(1).strip()
                self.remember(f"Owner {fact_type}: {value}", "personal")
                logger.info(f"Saved personal fact: {fact_type}={value}")

    # ------------------------------------------------------
    # Extended API
    # ------------------------------------------------------

    def recall_structured(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        return self.fabric.recall(query, limit=limit)

    def classify_and_store(self, text: str, category_hint: str | None = None) -> None:
        if category_hint:
            self.fabric.remember(MemoryRecord(text=text, category=category_hint))
            return
        self.fabric.classify_and_store(text)

    def memory_snapshot(self) -> Dict[str, Any]:
        return {
            "recent_conversations": len(self.conversation_buffer),
            "short_term_size": len(self.fabric.short_term),
            "world_model": self.fabric.world_model.snapshot(),
        }

    def _summarize_old_conversations(self) -> None:
        recent = list(self.conversation_buffer)[:60]
        summary_lines = ["Conversation summary:"]
        for turn in recent:
            summary_lines.append(f"User: {turn.user} | Jarvis: {turn.assistant}")
        self.remember("\n".join(summary_lines), "conversation_summary")

        keep = list(self.conversation_buffer)[-20:]
        self.conversation_buffer.clear()
        for turn in keep:
            self.conversation_buffer.append(turn)
