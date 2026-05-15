from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

from graph.neo4j_manager import Neo4jManager


@dataclass(slots=True)
class GraphSearchResult:
    entity_id: str
    score: float
    attributes: Dict[str, Any]


class GraphSearch:
    def __init__(self, neo4j: Neo4jManager | None = None) -> None:
        self.neo4j = neo4j

    def semantic_neighbors(self, entity_ids: List[str], top_k: int = 10) -> List[GraphSearchResult]:
        if self.neo4j is None or not self.neo4j.healthy():
            return []

        out: List[GraphSearchResult] = []
        seen = set()
        for entity_id in entity_ids:
            neighbors = self.neo4j.search_neighbors(entity_id=entity_id, depth=2, limit=top_k)
            for item in neighbors:
                nid = item.get("entity_id")
                if not nid or nid in seen:
                    continue
                seen.add(nid)
                out.append(
                    GraphSearchResult(
                        entity_id=nid,
                        score=0.65,
                        attributes=item.get("properties", {}),
                    )
                )
        return out[:top_k]
