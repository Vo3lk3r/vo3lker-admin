import asyncio
import threading
from contextlib import suppress
from dataclasses import dataclass

from src.logging_config import get_logger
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
        self._lock = threading.RLock()
        self._state_manager = None  # Lazy load to avoid circular imports if any
        self.logger = get_logger(__name__)

    def _get_sm(self):
        if self._state_manager is None:
            self._state_manager = get_shared_state_manager()
        return self._state_manager

    def check_and_reserve(self, estimated_tokens: int = 0) -> bool:
        """
        Check if we have enough budget.
        """
        self.logger.debug(f"DEBUG [CostControl]: check_and_reserve entering lock (est={estimated_tokens})")
        with self._lock:
            self.logger.debug("DEBUG [CostControl]: check_and_reserve acquired lock")
            # Sync from state if possible
            if self._state_manager:
                self.logger.debug("DEBUG [CostControl]: check_and_reserve calling sm.get")
                val = self._state_manager.get("system:token_budget:used", 0)
                self.logger.debug(f"DEBUG [CostControl]: check_and_reserve sm.get returned {val}")
                self._used = max(self._used, val)

            res = not (self._used + estimated_tokens > self._limit)
            self.logger.debug(f"DEBUG [CostControl]: check_and_reserve returning {res}")
            return res

    def consume(self, amount: int) -> None:
        """
        Record actual consumption and sync to shared state.
        """
        self.logger.debug(f"DEBUG [CostControl]: consume entering lock (amount={amount})")
        with self._lock:
            self.logger.debug("DEBUG [CostControl]: consume acquired lock")
            self._used += amount
            sm = self._get_sm()
            # PHASE 111: Use truly synchronous set_sync to avoid event loop hangs
            try:
                self.logger.debug("DEBUG [CostControl]: consume calling sm.set_sync")
                sm.set_sync("system:token_budget:used", self._used)
                sm.set_sync("system:token_budget:limit", self._limit)
                self.logger.debug("DEBUG [CostControl]: consume sm.set_sync returned")
            except Exception as e:
                # Fallback for non-async environments or nested loop issues
                self.logger.debug(f"State sync skipped or failed in sync context: {e}")
                pass

    def get_status(self) -> BudgetStatus:
        with self._lock:
            # Refresh from shared state to get updates from other processes
            sm = self._get_sm()
            val = sm.get("system:token_budget:used", self._used)
            self._used = max(self._used, val)
            shared_limit = sm.get("system:token_budget:limit", self._limit)
            # Prefer stricter limits to avoid stale high values weakening controls.
            with suppress(Exception):
                self._limit = min(int(self._limit), int(shared_limit))

            return BudgetStatus(
                used=self._used,
                limit=self._limit,
                is_exceeded=self._used >= self._limit,
                remaining=max(0, self._limit - self._used),
            )

    def set_limit(self, new_limit: int) -> None:
        with self._lock:
            self._limit = new_limit
            # Avoid blocking sync calls against a running event loop.
            try:
                sm = self._get_sm()
                loop = asyncio.get_running_loop()
                if loop.is_running():
                    if hasattr(sm.backend, "set_sync"):
                        sm.backend.set_sync("system:token_budget:limit", self._limit)
                    else:
                        loop.create_task(sm.set("system:token_budget:limit", self._limit, agent_name="cost_control"))
                else:
                    sm.set_sync("system:token_budget:limit", self._limit)
            except RuntimeError:
                try:
                    sm = self._get_sm()
                    sm.set_sync("system:token_budget:limit", self._limit)
                except Exception as e:
                    self.logger.debug(f"State sync skipped or failed in set_limit: {e}")
            except Exception as e:
                self.logger.debug(f"State sync skipped or failed in set_limit: {e}")

    def reset(self) -> None:
        with self._lock:
            self._used = 0
            try:
                sm = self._get_sm()
                loop = asyncio.get_running_loop()
                if loop.is_running():
                    if hasattr(sm.backend, "set_sync"):
                        sm.backend.set_sync("system:token_budget:used", 0)
                        sm.backend.set_sync("system:token_budget:limit", self._limit)
                    else:
                        loop.create_task(sm.set("system:token_budget:used", 0, agent_name="cost_control"))
                        loop.create_task(sm.set("system:token_budget:limit", self._limit, agent_name="cost_control"))
                else:
                    sm.set_sync("system:token_budget:used", 0)
                    sm.set_sync("system:token_budget:limit", self._limit)
            except RuntimeError:
                try:
                    sm = self._get_sm()
                    sm.set_sync("system:token_budget:used", 0)
                    sm.set_sync("system:token_budget:limit", self._limit)
                except Exception as e:
                    self.logger.debug(f"State sync skipped or failed in reset: {e}")
            except Exception as e:
                self.logger.debug(f"State sync skipped or failed in reset: {e}")


# Global singleton
_GLOBAL_BUDGET = TokenBudgetManager()


def get_token_budget() -> TokenBudgetManager:
    return _GLOBAL_BUDGET


def reset_token_budget_singleton() -> None:
    """Reset the global token budget singleton (Phase 111)."""
    global _GLOBAL_BUDGET
    _GLOBAL_BUDGET = TokenBudgetManager()
