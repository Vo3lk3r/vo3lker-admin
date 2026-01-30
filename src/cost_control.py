import asyncio
import threading
from dataclasses import dataclass

from src.shared_state import get_shared_state_manager


@dataclass
class BudgetStatus:
    used: int
    limit: int
    is_exceeded: bool
    remaining: int


class TokenBudgetManager:
    """
    Thread-safe manager for enforcing token budgets.
    Phase 12: Integrated with SharedStateManager for cross-process visibility.
    """

    def __init__(self, limit: int = 10_000_000):
        self._limit = limit
        self._used = 0
        self._lock = threading.Lock()
        self._state_manager = None  # Lazy load to avoid circular imports if any

    def _get_sm(self):
        if self._state_manager is None:
            self._state_manager = get_shared_state_manager()
        return self._state_manager

    def check_and_reserve(self, estimated_tokens: int = 0) -> bool:
        """
        Check if we have enough budget.
        """
        with self._lock:
            # Sync from state if possible
            if self._state_manager:
                val = self._state_manager.get("system:token_budget:used", 0)
                self._used = max(self._used, val)

            return not (self._used + estimated_tokens > self._limit)

    def consume(self, amount: int) -> None:
        """
        Record actual consumption and sync to shared state.
        """
        with self._lock:
            self._used += amount
            sm = self._get_sm()
            # We use a synchronous set if in a sync context, but SharedStateManager.set is async.
            # However, for the dashboard/audit we just need the value.
            # We can use a background task or just update the internal dict if it's the same process.
            # To be safe for the dashboard (which is a different process), we need to ensure it's saved.
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    loop.create_task(sm.set("system:token_budget:used", self._used))
                    loop.create_task(sm.set("system:token_budget:limit", self._limit))
                else:
                    asyncio.run(sm.set("system:token_budget:used", self._used))
                    asyncio.run(sm.set("system:token_budget:limit", self._limit))
            except Exception:
                # Fallback for non-async environments
                pass

    def get_status(self) -> BudgetStatus:
        with self._lock:
            # Refresh from shared state to get updates from other processes
            sm = self._get_sm()
            val = sm.get("system:token_budget:used", self._used)
            self._used = max(self._used, val)
            self._limit = sm.get("system:token_budget:limit", self._limit)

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
