import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from src.config import settings

logger = logging.getLogger(__name__)


@dataclass
class KnowledgePattern:
    """A learned pattern or policy shared across the mesh."""

    id: str
    pattern_type: str  # e.g., "failure_mode", "prompt_optimization", "compliance_rule"
    description: str
    metadata: dict[str, Any] = field(default_factory=dict)
    source_repo: str = "local"
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


class KnowledgeMeshManager:
    """
    Phase 29: Cross-Project Knowledge Mesh.
    Allows federated repositories to share learned patterns and cognitive insights.
    """

    def __init__(self):
        self.mesh_dir = settings.output_dir / "knowledge_mesh"
        self.local_patterns_file = self.mesh_dir / "local_patterns.json"
        self.mesh_dir.mkdir(parents=True, exist_ok=True)
        self.patterns: list[KnowledgePattern] = self._load_local_patterns()

    def _load_local_patterns(self) -> list[KnowledgePattern]:
        if not self.local_patterns_file.exists():
            return []
        try:
            with open(self.local_patterns_file, encoding="utf-8") as f:
                data = json.load(f)
                return [KnowledgePattern(**p) for p in data]
        except Exception as e:
            logger.error(f"Failed to load knowledge patterns: {e}")
            return []

    def _save_local_patterns(self):
        try:
            with open(self.local_patterns_file, "w", encoding="utf-8") as f:
                json.dump([p.__dict__ for p in self.patterns], f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save knowledge patterns: {e}")

    def register_pattern(self, pattern_type: str, description: str, metadata: dict[str, Any]):
        """Registers a new cognitive pattern learned by a local agent."""
        pattern_id = f"pattern_{len(self.patterns) + 1}_{datetime.now().strftime('%Y%m%d')}"
        new_pattern = KnowledgePattern(
            id=pattern_id, pattern_type=pattern_type, description=description, metadata=metadata
        )
        self.patterns.append(new_pattern)
        self._save_local_patterns()
        logger.info(f"New knowledge pattern registered: {pattern_id} ({pattern_type})")

    def get_relevant_patterns(self, query: str, pattern_type: str | None = None) -> list[KnowledgePattern]:
        """
        Retrieves patterns relevant to a specific task.
        In Phase 30, this will use semantic search via ChromaDB.
        """
        results = []
        for p in self.patterns:
            if pattern_type and p.pattern_type != pattern_type:
                continue
            if query.lower() in p.description.lower() or query.lower() in str(p.metadata).lower():
                results.append(p)
        return results

    def sync_mesh(self):
        """
        Simulates synchronization with other federated repos.
        In a real scenario, this would pull from/push to other nodes.
        """
        logger.info("Synchronizing Knowledge Mesh with federated nodes...")
        for repo_path in settings.federated_repos:
            remote_mesh_file = repo_path / "output" / "knowledge_mesh" / "local_patterns.json"
            if remote_mesh_file.exists():
                try:
                    with open(remote_mesh_file, encoding="utf-8") as f:
                        remote_data = json.load(f)
                        for p_data in remote_data:
                            # Add source repo info and prevent duplicates
                            p_data["source_repo"] = repo_path.name
                            if not any(p.id == p_data["id"] for p in self.patterns):
                                self.patterns.append(KnowledgePattern(**p_data))
                except Exception as e:
                    logger.error(f"Failed to sync with {repo_path}: {e}")

        self._save_local_patterns()


_MESH_MANAGER = None


def get_knowledge_mesh() -> KnowledgeMeshManager:
    global _MESH_MANAGER
    if _MESH_MANAGER is None:
        _MESH_MANAGER = KnowledgeMeshManager()
    return _MESH_MANAGER
