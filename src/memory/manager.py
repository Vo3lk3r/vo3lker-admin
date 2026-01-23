from typing import Any

from src.memory.vector_store import VectorSearchResult, VectorStore


class MemoryManager:
    """
    High-level interface for agent memory (RAG).
    """

    def __init__(self):
        self.vector_store = VectorStore()

    def add_memory(self, text: str, metadata: dict[str, Any] | None = None) -> str:
        """
        Store a single memory chunk.
        """
        ids = self.vector_store.add_documents([text], [metadata] if metadata else None)
        return ids[0]

    def retrieve_context(self, query: str, limit: int = 3) -> str:
        """
        Retrieve relevant context formatted for LLM prompt.
        """
        results = self.vector_store.query(query, n_results=limit)

        if not results:
            return "No relevant context found."

        context_parts = []
        for i, res in enumerate(results):
            source = res.metadata.get("source", "unknown")
            context_parts.append(f"[{i+1}] (Source: {source}): {res.document}")

        return "\n\n".join(context_parts)

    def search(self, query: str, limit: int = 5) -> list[VectorSearchResult]:
        """
        Raw search for dashboard/inspection.
        """
        return self.vector_store.query(query, n_results=limit)


# Singleton
_GLOBAL_MEMORY = None


def get_memory_manager() -> MemoryManager:
    global _GLOBAL_MEMORY
    if _GLOBAL_MEMORY is None:
        _GLOBAL_MEMORY = MemoryManager()
    return _GLOBAL_MEMORY
