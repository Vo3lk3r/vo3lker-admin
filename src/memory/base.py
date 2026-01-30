"""
Base interface for agent memory systems.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class MemoryItem:
    """A single item in memory."""

    content: str
    metadata: dict[str, Any]
    id: str | None = None
    score: float = 0.0  # Relevance score (0-1)


class MemoryInterface(ABC):
    """Abstract base class for memory implementations."""

    @abstractmethod
    def add(self, content: str, metadata: dict[str, Any] | None = None) -> str:
        """
        Add content to memory.

        Args:
            content: The text content to store.
            metadata: Optional metadata (e.g., source, timestamp, agent_name).

        Returns:
            The ID of the stored item.
        """
        pass

    @abstractmethod
    def search(self, query: str, limit: int = 5, min_score: float = 0.0) -> list[MemoryItem]:
        """
        Search memory for relevant items.

        Args:
            query: The search query.
            limit: Maximum number of results to return.
            min_score: Minimum relevance score threshold.

        Returns:
            List of matching MemoryItems sorted by relevance.
        """
        pass

    @abstractmethod
    def clear(self) -> None:
        """Clear all memory."""
        pass

    @abstractmethod
    def update_metadata(self, id: str, metadata: dict[str, Any]) -> None:
        """Update metadata for a specific memory item."""
        pass
