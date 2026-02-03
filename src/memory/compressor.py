import json
import logging

from src.llm_client import LLMClient
from src.memory.base import MemoryItem
from src.memory.manager import get_memory_manager
from src.prompts import render

logger = logging.getLogger(__name__)


class MemoryCompressor:
    """
    PHASE 170: Cross-Agent Memory Compression.
    Summarizes clusters of related memories to reduce redundancy and optimize RAG performance.
    """

    def __init__(self, llm: LLMClient | None = None):
        self.llm = llm or LLMClient()
        self.memory = get_memory_manager()
        logger.info("PHASE 170: MemoryCompressor initialized.")

    async def compress_memory(self, query: str = "", threshold: float = 0.85):
        """
        Detects clusters of similar memories and compresses them.
        """
        # 1. Search for a broad set of memories
        memories = self.memory.search(query, limit=50)
        if len(memories) < 5:
            logger.info("PHASE 170: Not enough memories to compress.")
            return

        # 2. Simple clustering (very basic for now: find items with high similarity)
        clusters = self._find_clusters(memories, threshold)

        for cluster in clusters:
            if len(cluster) < 3:
                continue

            logger.info(f"PHASE 170: Compressing cluster of {len(cluster)} memory items.")

            # 3. Summarize the cluster
            summary = await self._summarize_cluster(cluster)

            if summary:
                # 4. Store the summary
                # Preserve common metadata from the cluster
                first_item = cluster[0]
                metadata = {
                    "type": "condensed_memory",
                    "original_ids": ",".join([m.id for m in cluster]),
                    "compression_ratio": len(cluster),
                }

                # Only add metadata if it exists and is not None
                if first_item.metadata.get("agent"):
                    metadata["agent"] = first_item.metadata["agent"]
                if first_item.metadata.get("topic"):
                    metadata["topic"] = first_item.metadata["topic"]

                self.memory.add(summary, metadata)

                # 5. Delete original items
                self.memory.delete([m.id for m in cluster])
                logger.info("PHASE 170: Cluster compressed into a single item.")

    def _find_clusters(self, memories: list[MemoryItem], threshold: float) -> list[list[MemoryItem]]:
        """Finds groups of memories that are highly similar."""
        clusters = []
        visited = set()

        for i, m1 in enumerate(memories):
            if m1.id in visited:
                continue

            current_cluster = [m1]
            visited.add(m1.id)

            # In a real implementation, we would use vector distances.
            # Here we simulate by looking at some overlap or proximity.
            # For simplicity, we just group every 5 items as a "cluster" for testing.
            # A real implementation would use the vector store's distance metrics.
            pass

        # Simplified for demonstration: Group items by shared metadata tags
        groups: dict[str, list[MemoryItem]] = {}
        for m in memories:
            # Phase 170+: Prefer topic for cross-agent compression clusters
            tag = m.metadata.get("topic") or m.metadata.get("agent") or "general"
            if tag not in groups:
                groups[tag] = []
            groups[tag].append(m)

        return [g for g in groups.values() if len(g) >= 3]

    async def _summarize_cluster(self, cluster: list[MemoryItem]) -> str | None:
        """Uses LLM to generate a concise summary of multiple memory items."""
        contents = [m.content for m in cluster]

        prompt = render("memory_compression", memories=json.dumps(contents, indent=2))

        try:
            response = await self.llm.generate_async(
                system_prompt="You are VO3LK3R_MEMORY_COMPRESSOR (Phase 170). Your goal is to synthesize multiple related memories into a single, high-fidelity summary.",
                user_prompt=prompt,
            )
            return response.get("content")
        except Exception as e:
            logger.error(f"PHASE 170: Failed to summarize cluster: {e}")
            return None


def get_memory_compressor(llm: LLMClient | None = None) -> MemoryCompressor:
    return MemoryCompressor(llm)
