"""
Phase 78: Swarm-based Autonomous Knowledge Mesh.
Facilitates the federated exchange of learned patterns and insights across swarms.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import structlog

from src.config import settings
from src.shared_state import get_shared_state_manager

logger = structlog.get_logger(__name__)


@dataclass
class KnowledgeNode:
    swarm_id: str
    concept: str
    pattern_data: dict[str, Any]
    confidence: float
    source_repo: str = "local"
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    references: set[str] = field(default_factory=set)


class KnowledgeMeshEngine:
    """
    Engine for autonomous knowledge mesh across swarms.
    Phase 78 -> Phase 88: Federated Intelligence Sync.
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
        logger.info("KnowledgeMeshEngine (Phase 88) initialized.")

    async def publish_knowledge(self, swarm_id: str, concept: str, data: dict[str, Any], confidence: float):
        """Publish a new knowledge node to the local mesh."""
        node_id = f"{swarm_id}:{concept}"
        node = KnowledgeNode(swarm_id, concept, data, confidence)
        self.nodes[node_id] = node

        logger.info(f"PHASE 88: Published knowledge node '{node_id}' (Confidence: {confidence:.2f})")

        await self.state_manager.set(
            f"mesh:nodes:{node_id}",
            {
                "swarm": swarm_id,
                "concept": concept,
                "data": data,
                "confidence": confidence,
                "timestamp": node.timestamp,
                "source_repo": "local",
            },
        )

    async def query_mesh(
        self, concept: str, min_confidence: float = 0.5, include_federated: bool = True
    ) -> list[KnowledgeNode]:
        """Query the mesh for knowledge nodes related to a concept."""
        # 1. Local nodes
        results = [
            node
            for node in self.nodes.values()
            if concept.lower() in node.concept.lower() and node.confidence >= min_confidence
        ]

        # 2. Federated search
        if include_federated:
            federated_results = await self._search_federated_repos(concept, min_confidence)
            results.extend(federated_results)

        # Sort by confidence
        results.sort(key=lambda x: x.confidence, reverse=True)

        logger.info(
            f"PHASE 88: Mesh query for '{concept}' returned {len(results)} nodes (Federated: {include_federated})."
        )
        return results

    async def _search_federated_repos(self, concept: str, min_confidence: float) -> list[KnowledgeNode]:
        """Search for knowledge in other federated repositories."""
        federated_nodes = []
        for repo_path in settings.federated_repos:
            # Look for shared_state.json or knowledge_mesh files in remote repo
            # For Phase 88, we assume a simple filesystem-based sync or remote state access
            remote_mesh_dir = repo_path / "output" / "knowledge_mesh"
            remote_patterns_file = remote_mesh_dir / "local_patterns.json"

            if remote_patterns_file.exists():
                try:
                    import json

                    with open(remote_patterns_file, encoding="utf-8") as f:
                        data = json.load(f)
                        for p in data:
                            desc = p.get("description", "").lower()
                            p_type = p.get("pattern_type", "").lower()
                            if (concept.lower() in desc or concept.lower() in p_type) and p.get(
                                "confidence", 1.0
                            ) >= min_confidence:
                                node = KnowledgeNode(
                                    swarm_id=p.get("id", "remote"),
                                    concept=p.get("pattern_type", "insight"),
                                    pattern_data=p.get("metadata", {}),
                                    confidence=p.get("confidence", 0.8),
                                    source_repo=repo_path.name,
                                )
                                federated_nodes.append(node)
                except Exception as e:
                    logger.warning(f"Failed to search federated mesh in {repo_path}: {e}")

        return federated_nodes

    async def link_nodes(self, node_a_id: str, node_b_id: str):
        """Create a reference link between two knowledge nodes."""
        if node_a_id in self.nodes and node_b_id in self.nodes:
            self.nodes[node_a_id].references.add(node_b_id)
            self.nodes[node_b_id].references.add(node_a_id)
            logger.info(f"PHASE 78: Linked knowledge nodes '{node_a_id}' <-> '{node_b_id}'")


def get_knowledge_mesh_engine() -> KnowledgeMeshEngine:
    return KnowledgeMeshEngine()
