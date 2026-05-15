from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List


@dataclass(slots=True)
class Entity:
    entity_id: str
    label: str
    value: str
    confidence: float


class EntityExtractor:
    """
    Lightweight NER fallback for Graph RAG.
    Replaceable with spaCy/transformer NER without breaking interface.
    """

    EMAIL_RE = re.compile(r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-z]{2,}\b")
    URL_RE = re.compile(r"https?://[^\s]+")
    MONEY_RE = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?")

    def extract(self, text: str) -> List[Entity]:
        entities: List[Entity] = []

        for match in self.EMAIL_RE.finditer(text):
            entities.append(
                Entity(
                    entity_id=f"email:{match.group(0).lower()}",
                    label="Email",
                    value=match.group(0),
                    confidence=0.95,
                )
            )

        for match in self.URL_RE.finditer(text):
            url = match.group(0).rstrip(".,)")
            entities.append(
                Entity(
                    entity_id=f"url:{url.lower()}",
                    label="URL",
                    value=url,
                    confidence=0.95,
                )
            )

        for match in self.MONEY_RE.finditer(text):
            entities.append(
                Entity(
                    entity_id=f"money:{match.group(0)}",
                    label="Money",
                    value=match.group(0),
                    confidence=0.8,
                )
            )

        # Simple proper noun chunks heuristic
        words = text.split()
        for i in range(len(words) - 1):
            token = f"{words[i]} {words[i + 1]}"
            if token.istitle() and len(token) > 3:
                normalized = token.lower().replace(" ", "_")
                entities.append(
                    Entity(
                        entity_id=f"person_or_org:{normalized}",
                        label="Entity",
                        value=token,
                        confidence=0.55,
                    )
                )

        dedup: Dict[str, Entity] = {}
        for entity in entities:
            if entity.entity_id not in dedup or dedup[entity.entity_id].confidence < entity.confidence:
                dedup[entity.entity_id] = entity
        return list(dedup.values())
