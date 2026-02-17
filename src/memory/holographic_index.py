"""
Phase 112: Holographic Memory Indexing.
Implements hierarchical memory retrieval by clustering related memories
and generating high-level summary nodes (Holographic Nodes).
"""

import logging
from datetime import datetime
from typing import Any

from src.llm_client import LLMClient
from src.memory.base import MemoryInterface, MemoryItem
from src.memory.manager import get_memory_manager
from src.prompts import render

logger = logging.getLogger("HolographicMemory")


class HolographicMemoryManager(MemoryInterface):
    """
    Enhanced memory manager that uses hierarchical indexing for better context retrieval.
    """

    def __init__(self, base_memory: MemoryInterface | None = None):
        self.base_memory = base_memory or get_memory_manager()
        self.llm = LLMClient()
        self.cluster_threshold = 5  # Number of items before creating a summary node
        self.decay_threshold_days = 30  # Nodes older than this are candidates for decay
        self.min_importance_score = 0.3  # Minimum importance to keep during decay

    def add(self, content: str, metadata: dict[str, Any] | None = None) -> str:
        """Adds a memory and checks if a holographic cluster summary is needed."""
        # Ensure metadata has initial tracking fields
        final_metadata = metadata or {}
        if "access_count" not in final_metadata:
            final_metadata["access_count"] = 0
        if "last_accessed" not in final_metadata:
            final_metadata["last_accessed"] = datetime.now().isoformat()
        if "timestamp" not in final_metadata:
            final_metadata["timestamp"] = datetime.now().isoformat()

        # 1. Add to base memory
        mem_id = self.base_memory.add(content, final_metadata)

        # 2. Trigger holographic synthesis in background if it's a significant type
        topic = final_metadata.get("topic") or final_metadata.get("swarm_id")
        if topic and final_metadata.get("type") in ("neural_state", "insight", "report"):
            import asyncio

            asyncio.create_task(self.synthesize_holographic_nodes(topic))

        return mem_id

    async def synthesize_holographic_nodes(self, topic: str):
        """
        Scans recent memories for a topic and creates a summary node (hologram).
        Implements de-duplication by merging with existing nodes if found.
        """
        # Search for existing memories for this topic
        memories = self.base_memory.search(topic, limit=15)

        # De-duplication: Check if we already have a holographic node for this topic
        existing_holograms = [
            m for m in memories if m.metadata.get("type") == "holographic_node" and m.metadata.get("topic") == topic
        ]

        # Filter raw memories that aren't holograms
        raw_mems = [m for m in memories if m.metadata.get("type") != "holographic_node"]
        logger.info(f"PHASE 139: Found {len(raw_mems)} raw memories for topic: {topic}")

        if len(raw_mems) < 3:
            logger.warning(f"PHASE 139: Not enough raw memories ({len(raw_mems)}) to synthesize for topic: {topic}")
            return

        # Prepare context, including existing hologram if it exists
        context_list = []
        if existing_holograms:
            # PHASE 139: Merge ALL existing holograms into the context and delete them
            hologram_contents = [h.content for h in existing_holograms]
            context_list.append("EXISTING SUMMARIES:\n" + "\n".join(hologram_contents))

            # Delete all old holograms
            ids_to_delete = [h.id for h in existing_holograms]
            self.base_memory.delete(ids_to_delete)
            logger.info(f"PHASE 139: Merging {len(existing_holograms)} existing holographic nodes for: {topic}")

        context_list.extend([m.content for m in raw_mems])
        context = "\n".join(context_list)

        system_msg = render("holographic_indexer_system")
        user_msg = f"Memories to synthesize for '{topic}':\n{context}"

        try:
            response = await self.llm.generate_async(
                system_prompt=system_msg,
                user_prompt=user_msg,
                max_tokens=600,
                json_mode=True,
            )
            data = response.get("json", {})
            summary = data.get("summary", "No summary generated.")
            importance = data.get("importance", 0.5)

            # Add holographic node to memory
            self.base_memory.add(
                content=f"HOLOGRAPHIC NODE (Topic: {topic}):\n{summary}",
                metadata={
                    "type": "holographic_node",
                    "topic": topic,
                    "source_count": len(raw_mems),
                    "importance": importance,
                    "access_count": 0,
                    "last_accessed": datetime.now().isoformat(),
                    "timestamp": datetime.now().isoformat(),
                },
            )
            logger.info(f"PHASE 139: Holographic node synthesized/merged for topic: {topic} (Importance: {importance})")
        except Exception as e:
            logger.error(f"Holographic synthesis failed: {e}")

    async def run_decay_cycle(self):
        """
        PHASE 139: Memory Decay.
        Removes or compresses low-importance or very old holographic nodes.
        """
        logger.info("PHASE 139: Starting memory decay cycle...")
        # 1. Search for all holographic nodes
        # Since we can't easily 'list all', we search for the type marker
        holograms = self.base_memory.search("type:holographic_node", limit=100)

        now = datetime.now()
        deleted_count = 0

        for node in holograms:
            if node.metadata.get("type") != "holographic_node":
                continue

            ts_str = node.metadata.get("timestamp", now.isoformat())
            ts = datetime.fromisoformat(ts_str)
            age_days = (now - ts).days

            importance = node.metadata.get("importance", 0.5)
            access_count = node.metadata.get("access_count", 0)

            # Decay Logic:
            # - Very old nodes (> 90 days) with low importance are deleted
            # - Medium age nodes with 0 access are candidates

            should_delete = False
            if (
                age_days > 90
                and importance < 0.4
                or age_days > self.decay_threshold_days
                and importance < self.min_importance_score
                and access_count == 0
            ):
                should_delete = True

            if should_delete:
                self.base_memory.delete([node.id])
                deleted_count += 1
                logger.info(
                    f"PHASE 139: Decayed node '{node.metadata.get('topic')}' (Age: {age_days}d, Importance: {importance})"
                )

        logger.info(f"PHASE 139: Decay cycle finished. Removed {deleted_count} nodes.")

    def search(self, query: str, limit: int = 5, min_score: float = 0.0) -> list[MemoryItem]:
        """
        Hierarchical search: First looks for holographic nodes, then for raw memories.
        Updates access tracking.
        """
        # 1. Search for holographic nodes first
        holograms = self.base_memory.search(f"HOLOGRAPHIC NODE {query}", limit=2)

        # 2. Search for raw memories
        raw_mems = self.base_memory.search(query, limit=limit)

        # 3. Combine and deduplicate (prioritize holograms)
        seen_ids = set()
        combined = []
        for item in holograms + raw_mems:
            if item.id not in seen_ids:
                combined.append(item)
                seen_ids.add(item.id)

                # Tracking access (Simplified: we can't update easily, but we'll try if method exists)
                if hasattr(self.base_memory, "update_metadata"):
                    new_meta = item.metadata.copy()
                    new_meta["access_count"] = new_meta.get("access_count", 0) + 1
                    new_meta["last_accessed"] = datetime.now().isoformat()
                    try:
                        self.base_memory.update_metadata(item.id, new_meta)
                    except Exception:
                        pass

        return combined[:limit]

    def retrieve_context(self, query: str, limit: int = 3) -> str:
        """Formatted context including holographic insights."""
        items = self.search(query, limit=limit)
        if not items:
            return "No relevant context found."

        context_parts = []
        for i, item in enumerate(items):
            is_hologram = item.metadata.get("type") == "holographic_node"
            prefix = "[HOLOGRAPHIC INSIGHT]" if is_hologram else f"[{i + 1}]"
            context_parts.append(f"{prefix}: {item.content}")

        return "\n\n".join(context_parts)

    def clear(self) -> None:
        self.base_memory.clear()

    def delete(self, ids: list[str]) -> None:
        self.base_memory.delete(ids)

    def update_metadata(self, id: str, metadata: dict[str, Any]) -> None:
        """Update metadata in base memory."""
        self.base_memory.update_metadata(id, metadata)


# Singleton Pattern for Holographic Memory
_holographic_memory = None


def get_holographic_memory():
    global _holographic_memory
    if _holographic_memory is None:
        _holographic_memory = HolographicMemoryManager()
    return _holographic_memory
