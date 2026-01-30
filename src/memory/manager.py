from typing import Any

from src.memory.base import MemoryInterface, MemoryItem
from src.memory.vector_store import VectorStore


class MemoryManager(MemoryInterface):
    """
    High-level interface for agent memory (RAG).
    """

    def __init__(self, persist_dir: str | None = None):
        self.vector_store = VectorStore(persist_dir=persist_dir)

    def add(self, content: str, metadata: dict[str, Any] | None = None) -> str:
        """
        Store a single memory chunk.
        """
        ids = self.vector_store.add_documents([content], [metadata] if metadata else None)
        return ids[0]

    def search(self, query: str, limit: int = 5, min_score: float = 0.0) -> list[MemoryItem]:
        """
        Search memory for relevant items.
        """
        results = self.vector_store.query(query, n_results=limit)

        items = []
        for res in results:
            score = 1.0 - res.distance  # Simple distance to score conversion
            if score >= min_score:
                items.append(MemoryItem(id=res.id, content=res.document, metadata=res.metadata, score=score))
        return items

    def retrieve_context(self, query: str, limit: int = 3) -> str:
        """
        Retrieve relevant context formatted for LLM prompt.
        """
        items = self.search(query, limit=limit)

        if not items:
            return "No relevant context found."

        context_parts = []
        for i, item in enumerate(items):
            source = item.metadata.get("agent") or item.metadata.get("source", "unknown")
            context_parts.append(f"[{i + 1}] (Source: {source}): {item.content}")

        return "\n\n".join(context_parts)

    def clear(self) -> None:
        """Clear all memory."""
        self.vector_store.clear()

    def delete(self, ids: list[str]) -> None:
        """Delete specific memory items by ID."""
        self.vector_store.delete(ids)

    def update_metadata(self, id: str, metadata: dict[str, Any]) -> None:
        """Update metadata for a specific memory item."""
        self.vector_store.update_metadata(id, metadata)


# Singleton
_GLOBAL_MEMORY = None


def get_memory_manager() -> MemoryInterface:
    global _GLOBAL_MEMORY
    if _GLOBAL_MEMORY is None:
        from src.config import settings

        if settings.federated_repos:
            from src.memory.federated_manager import get_federated_memory_manager

            _GLOBAL_MEMORY = get_federated_memory_manager()
        else:
            _GLOBAL_MEMORY = MemoryManager()
    return _GLOBAL_MEMORY


def reset_memory_manager_singleton():
    """Reset the global memory manager instance (for testing)."""
    global _GLOBAL_MEMORY
    _GLOBAL_MEMORY = None
