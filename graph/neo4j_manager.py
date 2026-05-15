from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

from loguru import logger

try:
    from neo4j import GraphDatabase
except Exception:
    GraphDatabase = None


@dataclass(slots=True)
class Neo4jConfig:
    uri: str
    user: str
    password: str


class Neo4jManager:
    def __init__(self, config: Neo4jConfig) -> None:
        self.config = config
        self.driver = None
        if GraphDatabase is None:
            logger.warning("neo4j package unavailable, graph DB disabled.")
            return
        try:
            self.driver = GraphDatabase.driver(config.uri, auth=(config.user, config.password))
        except Exception as exc:
            logger.error(f"Failed to connect Neo4j: {exc}")
            self.driver = None

    def healthy(self) -> bool:
        return self.driver is not None

    def close(self) -> None:
        if self.driver is not None:
            self.driver.close()

    def upsert_entity(self, entity_id: str, label: str, properties: Dict[str, Any]) -> None:
        if self.driver is None:
            return
        query = f"""
        MERGE (n:{label} {{entity_id: $entity_id}})
        SET n += $props
        """
        with self.driver.session() as session:
            session.run(query, entity_id=entity_id, props=properties)

    def upsert_relationship(
        self,
        source_id: str,
        source_label: str,
        rel_type: str,
        target_id: str,
        target_label: str,
        rel_props: Dict[str, Any] | None = None,
    ) -> None:
        if self.driver is None:
            return
        query = f"""
        MERGE (a:{source_label} {{entity_id: $source_id}})
        MERGE (b:{target_label} {{entity_id: $target_id}})
        MERGE (a)-[r:{rel_type}]->(b)
        SET r += $rel_props
        """
        with self.driver.session() as session:
            session.run(
                query,
                source_id=source_id,
                target_id=target_id,
                rel_props=rel_props or {},
            )

    def search_neighbors(self, entity_id: str, depth: int = 2, limit: int = 25) -> List[Dict[str, Any]]:
        if self.driver is None:
            return []
        query = """
        MATCH (n {entity_id:$entity_id})-[*1..$depth]-(m)
        RETURN m.entity_id AS entity_id, labels(m) AS labels, properties(m) AS props
        LIMIT $limit
        """
        with self.driver.session() as session:
            rows = session.run(query, entity_id=entity_id, depth=depth, limit=limit)
            return [
                {
                    "entity_id": row["entity_id"],
                    "labels": row["labels"],
                    "properties": row["props"],
                }
                for row in rows
            ]

    def query(self, query: str, params: Dict[str, Any] | None = None) -> List[Dict[str, Any]]:
        if self.driver is None:
            return []
        with self.driver.session() as session:
            rows = session.run(query, **(params or {}))
            return [dict(row) for row in rows]
