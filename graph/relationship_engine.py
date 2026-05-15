from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List

from graph.entity_extractor import Entity
from graph.neo4j_manager import Neo4jManager


@dataclass(slots=True)
class RelationshipEdge:
    source_id: str
    relation: str
    target_id: str
    confidence: float
    metadata: Dict[str, str]


class RelationshipEngine:
    def __init__(self, neo4j: Neo4jManager | None = None) -> None:
        self.neo4j = neo4j

    def infer_relationships(self, entities: Iterable[Entity], source_text: str) -> List[RelationshipEdge]:
        entities = list(entities)
        edges: List[RelationshipEdge] = []
        for idx, left in enumerate(entities):
            for right in entities[idx + 1 :]:
                relation = "MENTIONS_WITH"
                if left.label == "Person" and right.label == "Organization":
                    relation = "AFFILIATED_WITH"
                edges.append(
                    RelationshipEdge(
                        source_id=left.entity_id,
                        relation=relation,
                        target_id=right.entity_id,
                        confidence=min(left.confidence, right.confidence),
                        metadata={"source_excerpt": source_text[:180]},
                    )
                )
        return edges

    def persist(self, entities: Iterable[Entity], edges: Iterable[RelationshipEdge]) -> None:
        if self.neo4j is None or not self.neo4j.healthy():
            return
        for entity in entities:
            self.neo4j.upsert_entity(
                entity_id=entity.entity_id,
                label=entity.label,
                properties={"value": entity.value, "confidence": entity.confidence},
            )
        for edge in edges:
            self.neo4j.upsert_relationship(
                source_id=edge.source_id,
                source_label="Entity",
                rel_type=edge.relation,
                target_id=edge.target_id,
                target_label="Entity",
                rel_props={"confidence": edge.confidence, **edge.metadata},
            )
