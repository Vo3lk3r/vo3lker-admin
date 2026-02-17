from typing import Any

from src.config import settings
from src.memory.base import MemoryInterface, MemoryItem
from src.memory.manager import MemoryManager
from src.memory.vector_store import VectorStore


class FederatedMemoryManager(MemoryInterface):
    """
    Federated interface for agent memory, allowing search across multiple repositories.
    """

    def __init__(self):
        self.local_manager = MemoryManager()
        self.external_managers: list[MemoryManager] = []

        # Initialize external managers for federated repos
        for repo_path in settings.federated_repos:
            # Assume each repo has its chroma_db in 'data/chroma_db'
            external_db_path = repo_path / "data" / "chroma_db"
            if external_db_path.exists():
                print(f"Initializing federated memory for repo: {repo_path}")
                self.external_managers.append(
                    MemoryManager(vector_store=VectorStore(persist_dir=str(external_db_path)))
                )
            else:
                print(f"Warning: Federated repo {repo_path} does not have a chroma_db at {external_db_path}")

    def add(self, content: str, metadata: dict[str, Any] | None = None) -> str:
        """
        Store a single memory chunk in the LOCAL store only.
        """
        return self.local_manager.add(content, metadata)

    def broadcast(self, content: str, metadata: dict[str, Any] | None = None) -> list[str]:
        """
        PHASE 165: Bidirectional State Sync.
        Broadcasts a memory update to ALL federated repositories.
        """
        results = []
        # Add to local
        results.append(self.add(content, metadata))

        # Add to all external managers
        for manager in self.external_managers:
            try:
                results.append(manager.add(content, metadata))
            except Exception as e:
                print(f"Warning: Failed to broadcast to external manager: {e}")

        return results

    def search(self, query: str, limit: int = 5, min_score: float = 0.0) -> list[MemoryItem]:
        """
        Search memory across ALL configured repositories.
        """
        all_results: list[MemoryItem] = []

        # Search local
        all_results.extend(self.local_manager.search(query, limit=limit, min_score=min_score))

        # Search external
        for manager in self.external_managers:
            # We add metadata to indicate source repo if possible
            results = manager.search(query, limit=limit, min_score=min_score)
            all_results.extend(results)

        # Re-sort by score and limit
        all_results.sort(key=lambda x: x.score, reverse=True)
        return all_results[:limit]

    def retrieve_context(self, query: str, limit: int = 10, prefetched_items: list[str] | None = None) -> str:
        """
        Retrieve relevant context formatted for LLM prompt across all repos.
        Uses token-aware pruning from the local manager.
        """
        all_items = self.search(query, limit=limit)

        context_parts = []
        current_tokens = 0
        # Use local_manager's limit
        max_tokens = getattr(self.local_manager, "max_context_tokens", 4096)

        # 1. Process prefetched items
        if prefetched_items:
            for i, content in enumerate(prefetched_items):
                formatted_item = f"[PREFETCH-{i + 1}]: {content}"
                item_tokens = (
                    self.local_manager._count_tokens(formatted_item)
                    if hasattr(self.local_manager, "_count_tokens")
                    else len(formatted_item) // 4
                )
                if current_tokens + item_tokens > max_tokens:
                    break
                context_parts.append(formatted_item)
                current_tokens += item_tokens

        # 2. Process search results
        for i, item in enumerate(all_items):
            source = item.metadata.get("agent") or item.metadata.get("source", "unknown")
            repo = item.metadata.get("repo", "local")
            formatted_item = f"[{i + 1}] (Repo: {repo}, Source: {source}): {item.content}"

            # Avoid duplication
            if any(item.content in cp for cp in context_parts):
                continue

            item_tokens = (
                self.local_manager._count_tokens(formatted_item)
                if hasattr(self.local_manager, "_count_tokens")
                else len(formatted_item) // 4
            )

            if current_tokens + item_tokens > max_tokens:
                break

            context_parts.append(formatted_item)
            current_tokens += item_tokens

        if not context_parts:
            return "No relevant context found across federated repositories."

        return "\n\n".join(context_parts)

    def clear(self) -> None:
        """Clear only the LOCAL memory."""
        self.local_manager.clear()

    def search_neural_states(self, query: str, limit: int = 3) -> list[MemoryItem]:
        """
        Specialized search for neural states across federated repositories.
        """
        neural_query = f"TYPE: neural_state {query}"
        return self.search(neural_query, limit=limit)

    def delete(self, ids: list[str]) -> None:
        """Delete specific memory items from the LOCAL store by ID."""
        self.local_manager.delete(ids)

    def update_metadata(self, id: str, metadata: dict[str, Any]) -> None:
        """Update metadata for a specific memory item in the LOCAL store."""
        self.local_manager.update_metadata(id, metadata)


# Singleton
_GLOBAL_FEDERATED_MEMORY = None


def get_federated_memory_manager() -> FederatedMemoryManager:
    global _GLOBAL_FEDERATED_MEMORY
    if _GLOBAL_FEDERATED_MEMORY is None:
        _GLOBAL_FEDERATED_MEMORY = FederatedMemoryManager()
    return _GLOBAL_FEDERATED_MEMORY
