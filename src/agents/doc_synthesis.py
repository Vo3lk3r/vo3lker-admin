"""
Phase 77: Swarm-based Autonomous Documentation Synthesis.
Automatically generates and updates documentation based on swarm activities.
"""

import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import structlog

from src.shared_state import get_shared_state_manager

logger = structlog.get_logger(__name__)


@dataclass
class DocFragment:
    swarm_id: str
    topic: str
    content: str
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    version: int = 1


class DocSynthesisEngine:
    """
    Engine for autonomous documentation synthesis across swarms.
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
        self.fragments: dict[str, list[DocFragment]] = {}
        self._initialized = True
        logger.info("DocSynthesisEngine (Phase 77) initialized.")

    async def capture_insight(self, swarm_id: str, topic: str, insight_data: dict[str, Any]):
        """Capture a documentation fragment from a swarm interaction."""
        content = f"### {topic}\n"
        content += f"**Timestamp:** {datetime.now().isoformat()}\n\n"
        content += f"**Insight:**\n```json\n{json.dumps(insight_data, indent=2)}\n```\n"

        fragment = DocFragment(swarm_id, topic, content)

        if swarm_id not in self.fragments:
            self.fragments[swarm_id] = []
        self.fragments[swarm_id].append(fragment)

        logger.info(f"PHASE 77: Captured documentation fragment for '{swarm_id}' on topic '{topic}'")

        # Persist to shared state
        await self.state_manager.set(
            f"docs:fragments:{swarm_id}:{topic}",
            {"content": content, "version": fragment.version, "timestamp": fragment.timestamp},
        )

    async def synthesize_manual(self, swarm_id: str) -> str:
        """Synthesize all fragments for a swarm into a coherent manual."""
        if swarm_id not in self.fragments or not self.fragments[swarm_id]:
            return f"# Swarm Manual: {swarm_id}\n\nNo documentation fragments available yet."

        full_doc = f"# Swarm Manual: {swarm_id}\n\n"
        full_doc += f"Generated on: {datetime.now().isoformat()}\n\n"

        for fragment in sorted(self.fragments[swarm_id], key=lambda x: x.timestamp):
            full_doc += fragment.content + "\n---\n\n"

        logger.info(
            f"PHASE 77: Synthesized full manual for swarm '{swarm_id}' ({len(self.fragments[swarm_id])} fragments)"
        )
        return full_doc


def get_doc_synthesis_engine() -> DocSynthesisEngine:
    return DocSynthesisEngine()
