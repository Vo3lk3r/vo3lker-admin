from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class EvaluationResult:
    """Result of an evaluation run."""

    score: float
    """Score between 0.0 and 1.0"""

    reason: str
    """Explanation of the score"""

    metadata: dict[str, Any] | None = None
    """Additional details (e.g. failed checks)"""


class BaseEvaluator(ABC):
    """Abstract base class for all evaluators."""

    @abstractmethod
    async def evaluate(self, content: str, context: dict[str, Any] | None = None) -> EvaluationResult:
        """
        Evaluate the given content.

        Args:
            content: The text or output to evaluate
            context: Optional context (e.g. prompt used, expected persona)

        Returns:
            EvaluationResult with score and reason
        """
        pass
