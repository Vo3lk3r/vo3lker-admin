import asyncio
from typing import Any

import tiktoken

from src.logging_config import get_logger
from src.memory.base import MemoryInterface, MemoryItem
from src.memory.vector_store import VectorStore

logger = get_logger(__name__)


class MemoryManager(MemoryInterface):
    """
    Standard implementation of the MemoryInterface.
    Uses VectorStore for semantic persistence.
    """

    def __init__(self, vector_store: VectorStore | None = None, max_context_tokens: int = 4000):
        self.vector_store = vector_store or VectorStore()
        self.max_context_tokens = max_context_tokens
        self._tokenizer = None
        logger.debug(
            "MemoryManager initialized",
            instance_id=id(self),
            vector_store_id=id(self.vector_store),
            max_context_tokens=max_context_tokens,
        )

    def _get_tokenizer(self):
        if self._tokenizer is None:
            try:
                # Default to cl100k_base (GPT-4/3.5)
                self._tokenizer = tiktoken.get_encoding("cl100k_base")
            except Exception as e:
                logger.error("failed_to_load_tokenizer", error=str(e))

                # Fallback to simple whitespace tokenizer if tiktoken fails
                class FallbackTokenizer:
                    def encode(self, text):
                        return text.split()

                self._tokenizer = FallbackTokenizer()
        return self._tokenizer

    def _count_tokens(self, text: str) -> int:
        return len(self._get_tokenizer().encode(text))

    def add(self, content: str, metadata: dict[str, Any] | None = None) -> str:
        """
        Store a single memory chunk.
        """
        ids = self.vector_store.add_documents([content], [metadata] if metadata else None)

        # Trigger background compaction check
        try:
            from src.memory.compactor import compactor

            loop = asyncio.get_running_loop()
            if loop.is_running():
                loop.create_task(compactor.check_and_compact())
        except (RuntimeError, ImportError):
            pass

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

    def retrieve_context(self, query: str, limit: int = 10, prefetched_items: list[str] | None = None) -> str:
        """
        Retrieve relevant context formatted for LLM prompt.
        Uses token-based pruning with importance-based prioritization
        and holographic summarization fallback for long sessions.
        """
        items = self.search(query, limit=limit)

        # PHASE 140: Multi-stage Ranking (Priority > Score > Recency)
        for item in items:
            priority_val = 0.5
            meta = item.metadata or {}
            if meta.get("priority") == "high":
                priority_val = 1.0
            elif meta.get("priority") == "low":
                priority_val = 0.2

            # Combine vector score with manual priority
            item.score = (item.score * 0.7) + (priority_val * 0.3)

        # Sort by final combined score
        items.sort(key=lambda x: x.score, reverse=True)

        context_parts = []
        pruned_parts = []
        current_tokens = 0

        # 1. Process prefetched items first (high priority cache)
        if prefetched_items:
            for i, content in enumerate(prefetched_items):
                formatted_item = f"[PREFETCH-{i + 1}]: {content}"
                item_tokens = self._count_tokens(formatted_item)
                if current_tokens + item_tokens > self.max_context_tokens:
                    pruned_parts.append(content)
                    continue
                context_parts.append(formatted_item)
                current_tokens += item_tokens

        # 2. Add ranked live search results
        for i, item in enumerate(items):
            source = item.metadata.get("agent") or item.metadata.get("source", "unknown")
            formatted_item = f"[{i + 1}] (Source: {source}, Score: {item.score:.2f}): {item.content}"

            # Avoid duplication
            if any(item.content in cp for cp in context_parts):
                continue

            item_tokens = self._count_tokens(formatted_item)
            if current_tokens + item_tokens > self.max_context_tokens:
                pruned_parts.append(item.content)
                continue

            context_parts.append(formatted_item)
            current_tokens += item_tokens

        # PHASE 140: Holographic Summarization Fallback
        # If we pruned significant content, try to summarize it into a compact block
        if pruned_parts and len(pruned_parts) > 1:
            summary_block = self._summarize_pruned_items(pruned_parts)
            if summary_block:
                # Insert summary at the end if there's still room, or replace the last item
                summary_tokens = self._count_tokens(summary_block)
                while context_parts and (current_tokens + summary_tokens > self.max_context_tokens):
                    removed = context_parts.pop()
                    current_tokens -= self._count_tokens(removed)

                context_parts.append(f"[CONTEXT-SUMMARY]: {summary_block}")
                current_tokens += summary_tokens

        if not context_parts:
            return "No relevant context found."

        result = "\n\n".join(context_parts)
        logger.info(
            "context_retrieved_optimized",
            query=query,
            items_used=len(context_parts),
            items_pruned=len(pruned_parts),
            total_tokens=current_tokens,
            limit=self.max_context_tokens,
        )
        return result

    def _summarize_pruned_items(self, pruned_contents: list[str]) -> str | None:
        """
        Attempts to condense pruned items into a single high-density summary.
        """
        if not pruned_contents:
            return None

        try:
            from src.llm_client import LLMClient

            llm = LLMClient()

            if not llm.is_available():
                # Simple concatenation fallback if LLM is offline
                combined = " | ".join(pruned_contents[:3])
                return f"(Truncated items summary): {combined[:200]}..."

            # Synchronous-wrapped call for the retrieval pipeline
            # Note: retrieve_context is sync, so we use the sync generate
            system_prompt = "You are VO3LK3R_CONTEXT_PRUNER. Summarize the following discarded context items into one dense paragraph."
            user_prompt = "Items to summarize:\n" + "\n".join([f"- {c[:300]}" for c in pruned_contents[:10]])

            response = llm.generate(
                system_prompt=system_prompt, user_prompt=user_prompt, max_tokens=200, temperature=0.2
            )

            if response and "content" in response:
                return response["content"]
        except Exception as e:
            logger.warning(f"Failed to summarize pruned items: {e}")

        return None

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

    # Debug logging for instance tracking
    vs_id = "N/A"
    if hasattr(_GLOBAL_MEMORY, "vector_store"):
        vs_id = id(_GLOBAL_MEMORY.vector_store)
    elif hasattr(_GLOBAL_MEMORY, "local_manager") and hasattr(_GLOBAL_MEMORY.local_manager, "vector_store"):
        vs_id = id(_GLOBAL_MEMORY.local_manager.vector_store)

    logger.debug("get_memory_manager returning instance", instance_id=id(_GLOBAL_MEMORY), vector_store_id=vs_id)
    return _GLOBAL_MEMORY


def reset_memory_manager_singleton():
    """Reset the global memory manager instance (for testing)."""
    global _GLOBAL_MEMORY
    _GLOBAL_MEMORY = None
