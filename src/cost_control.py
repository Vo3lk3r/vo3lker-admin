import threading
from dataclasses import dataclass


@dataclass
class BudgetStatus:
    used: int
    limit: int
    is_exceeded: bool
    remaining: int


class TokenBudgetManager:
    """
    Thread-safe manager for enforcing token budgets.
    """

    def __init__(self, limit: int = 10_000_000):
        self._limit = limit
        self._used = 0
        self._lock = threading.Lock()

    def check_and_reserve(self, estimated_tokens: int = 0) -> bool:
        """
        Check if we have enough budget.

        Args:
            estimated_tokens: Optional amount to check against remaining

        Returns:
            True if within budget, False otherwise
        """
        with self._lock:
            return not (self._used + estimated_tokens > self._limit)

    def consume(self, amount: int) -> None:
        """
        Record actual consumption.
        """
        with self._lock:
            self._used += amount

    def get_status(self) -> BudgetStatus:
        with self._lock:
            return BudgetStatus(
                used=self._used,
                limit=self._limit,
                is_exceeded=self._used >= self._limit,
                remaining=max(0, self._limit - self._used),
            )

    def set_limit(self, new_limit: int) -> None:
        with self._lock:
            self._limit = new_limit

    def reset(self) -> None:
        with self._lock:
            self._used = 0


# Global singleton
_GLOBAL_BUDGET = TokenBudgetManager()


def get_token_budget() -> TokenBudgetManager:
    return _GLOBAL_BUDGET
