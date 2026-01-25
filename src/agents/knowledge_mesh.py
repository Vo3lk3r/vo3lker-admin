"""
Phase 78: Swarm-based Autonomous Knowledge Mesh.
Facilitates the federated exchange of learned patterns and insights across swarms.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import structlog

from src.shared_state import get_shared_state_manager

logger = structlog.get_logger(__name__)


@dataclass
class KnowledgeNode:
    swarm_id: str
    concept: str
    pattern_data: dict[str, Any]
    confidence: float
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    references: set[str] = field(default_factory=set)


class KnowledgeMeshEngine:
    """
    Engine for autonomous knowledge mesh across swarms.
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
        self.state_manager = get_shared_state_manager()
        self.nodes: dict[str, KnowledgeNode] = {}
        self._initialized = True
        logger.info("KnowledgeMeshEngine (Phase 78) initialized.")

    async def publish_knowledge(self, swarm_id: str, concept: str, data: dict[str, Any], confidence: float):
        """Publish a new knowledge node to the mesh."""
        node_id = f"{swarm_id}:{concept}"
        node = KnowledgeNode(swarm_id, concept, data, confidence)
        self.nodes[node_id] = node

        logger.info(f"PHASE 78: Published knowledge node '{node_id}' (Confidence: {confidence:.2f})")

        await self.state_manager.set(
            f"mesh:nodes:{node_id}",
            {
                "swarm": swarm_id,
                "concept": concept,
                "data": data,
                "confidence": confidence,
                "timestamp": node.timestamp,
            },
        )

    async def query_mesh(self, concept: str, min_confidence: float = 0.5) -> list[KnowledgeNode]:
        """Query the mesh for knowledge nodes related to a concept."""
        results = [
            node
            for node in self.nodes.values()
            if concept.lower() in node.concept.lower() and node.confidence >= min_confidence
        ]

        # Sort by confidence
        results.sort(key=lambda x: x.confidence, reverse=True)

        logger.info(f"PHASE 78: Mesh query for '{concept}' returned {len(results)} nodes.")
        return results

    async def link_nodes(self, node_a_id: str, node_b_id: str):
        """Create a reference link between two knowledge nodes."""
        if node_a_id in self.nodes and node_b_id in self.nodes:
            self.nodes[node_a_id].references.add(node_b_id)
            self.nodes[node_b_id].references.add(node_a_id)
            logger.info(f"PHASE 78: Linked knowledge nodes '{node_a_id}' <-> '{node_b_id}'")


def get_knowledge_mesh_engine() -> KnowledgeMeshEngine:
    return KnowledgeMeshEngine()
