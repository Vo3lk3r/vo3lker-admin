"""
Phase 119: Real-Time Knowledge Graph Synthesis.
Builds and maintains a graph of entities and relations from agent interactions.
"""

import os
from dataclasses import dataclass, field
from typing import Any

from src.llm_client import LLMClient
from src.logging_config import get_logger
from src.prompts import render

logger = get_logger(__name__)


@dataclass
class Entity:
    id: str
    label: str
    properties: dict[str, Any] = field(default_factory=dict)
    source_agent: str = "system"


@dataclass
class Relation:
    source_id: str
    target_id: str
    relation_type: str
    properties: dict[str, Any] = field(default_factory=dict)


class KnowledgeGraph:
    """
    Graph-based memory for entities and relations.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self.entities: dict[str, Entity] = {}
        self.relations: list[Relation] = []
        self.llm_client = LLMClient(model="llama3.1:8b")
        from src.shared_state import get_shared_state_manager

        self.state_manager = get_shared_state_manager()
        self._initialized = True
        logger.info("PHASE 119/050: KnowledgeGraph initialized with Federated Support.")

    async def publish_to_federation(self, entity_or_relation: Entity | Relation):
        """PHASE 050: Publishes knowledge to the federated shared state via Redis Pub/Sub."""
        from dataclasses import asdict

        channel = "global:knowledge:updates"
        payload = {
            "type": "entity" if isinstance(entity_or_relation, Entity) else "relation",
            "data": asdict(entity_or_relation),
            "origin_repo": os.path.basename(os.getcwd()),
        }

        # 1. Update the 'last_update' state for tracking (Differential)
        await self.state_manager.set(f"knowledge:last_update:{payload['origin_repo']}", payload)

        # 2. Publish to the real-time Pub/Sub channel for other agents/repos
        await self.state_manager.publish(channel, payload)

        logger.info(f"PHASE 050: Knowledge published to federation channel '{channel}': {payload['type']}")

    async def extract_from_text(self, text: str, agent_name: str):
        """
        Uses LLM to extract entities and relations from text and adds them to the graph.
        """
        if os.getenv("VO3LK3R_TEST_MODE") == "1":
            logger.info("PHASE 119: Knowledge extraction disabled in TEST_MODE.")
            return

        system_msg = render("knowledge_graph_extractor_system")
        user_msg = render("knowledge_graph_extraction_user", text=text)

        try:
            response = await self.llm_client.generate_async(
                system_prompt=system_msg,
                user_prompt=user_msg,
            )
            content = response.get("content", "") if isinstance(response, dict) else response

            if not content:
                logger.warning("PHASE 119: LLM returned empty content for knowledge extraction.")
                return

            # Robust JSON parsing
            from src.utils.json_utils import parse_json_robustly

            data = parse_json_robustly(content)

            if not data:
                logger.error(f"PHASE 119: Knowledge extraction failed to parse JSON from content: {content[:100]}...")
                return

            if not isinstance(data, dict):
                logger.error("PHASE 119: Knowledge extraction payload must be a JSON object.")
                return

            entities = data.get("entities", [])
            relations = data.get("relations", [])
            if not isinstance(entities, list):
                entities = []
            if not isinstance(relations, list):
                relations = []

            for ent_data in entities:
                if not isinstance(ent_data, dict):
                    continue
                ent_id = ent_data.get("id")
                if ent_id:
                    properties = ent_data.get("properties", {})
                    if not isinstance(properties, dict):
                        properties = {}
                    self.entities[ent_id] = Entity(
                        id=ent_id,
                        label=ent_data.get("label", "Unknown"),
                        properties=properties,
                        source_agent=agent_name,
                    )
                    # Add name to properties if available
                    if "name" in ent_data:
                        self.entities[ent_id].properties["name"] = ent_data["name"]

                    # PHASE 050: Publish to federation
                    await self.publish_to_federation(self.entities[ent_id])

            for rel_data in relations:
                if not isinstance(rel_data, dict):
                    continue
                source = rel_data.get("source")
                target = rel_data.get("target")
                rel_type = rel_data.get("type")
                if source and target and rel_type:
                    rel_properties = rel_data.get("properties", {})
                    if not isinstance(rel_properties, dict):
                        rel_properties = {}
                    new_rel = Relation(
                        source_id=source,
                        target_id=target,
                        relation_type=rel_type,
                        properties=rel_properties,
                    )
                    self.relations.append(new_rel)

                    # PHASE 050: Publish to federation
                    await self.publish_to_federation(new_rel)

            logger.info(
                f"PHASE 119: Extracted {len(entities)} entities and {len(relations)} relations for {agent_name}"
            )

        except Exception as e:
            logger.error(f"PHASE 119: Knowledge extraction failed: {e}")

    def get_related_entities(self, entity_id: str) -> list[dict]:
        """Returns all relations for a specific entity."""
        results = []
        for rel in self.relations:
            if rel.source_id == entity_id:
                results.append({"type": "outgoing", "relation": rel.relation_type, "target": rel.target_id})
            elif rel.target_id == entity_id:
                results.append({"type": "incoming", "relation": rel.relation_type, "source": rel.source_id})
        return results

    def dump_graph(self) -> dict:
        """Returns the full graph as a dictionary."""
        return {
            "entities": {k: {"label": v.label, "properties": v.properties} for k, v in self.entities.items()},
            "relations": [
                {"source": r.source_id, "target": r.target_id, "type": r.relation_type} for r in self.relations
            ],
        }


_graph = None


def get_knowledge_graph() -> KnowledgeGraph:
    global _graph
    if _graph is None:
        _graph = KnowledgeGraph()
    return _graph
