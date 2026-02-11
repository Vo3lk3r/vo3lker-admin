"""
Governance Action Handler - Automated self-healing for vo3lkr-setup-check.

This module implements the "Self-Healing" logic for Phase 12.
It takes corrective actions when performance governance triggers are violated.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.cost_control import get_token_budget
from src.hash_cache import get_cached_hasher
from src.logging_config import get_logger

logger = get_logger(__name__)


class GovernanceActionHandler:
    """Handles self-healing actions triggered by governance violations."""

    def __init__(self):
        # We use the global singleton hasher
        self.hasher = get_cached_hasher()
        self.log_path = Path("output/governance_actions.jsonl")

    def handle_violations(self, violations: list[str], metrics: Any) -> list[str]:
        """
        Execute healing actions for detected violations.

        Args:
            violations: List of trigger IDs (e.g. "CACHE_HIT_RATE_LOW")
            metrics: Current PerformanceMetrics instance

        Returns:
            List of descriptions for actions taken.
        """
        actions_taken = []

        # Phase 12.1: Cache Healing
        if "CACHE_HIT_RATE_LOW" in violations:
            action = self._optimize_cache(metrics)
            if action:
                actions_taken.append(action)

        # Phase 12.2: Dynamic Token Limits
        if "TOKEN_USAGE_HIGH" in violations:
            action = self._adjust_token_limits(metrics)
            if action:
                actions_taken.append(action)

        # Phase 12.3: Performance Optimization (P95/Hashing)
        if "HASHING_RATIO_HIGH" in violations:
            action = self._handle_hashing_high(metrics)
            if action:
                actions_taken.append(action)

        if "P95_REGRESSION" in violations:
            action = self._handle_p95_regression(metrics)
            if action:
                actions_taken.append(action)

        if actions_taken:
            self._log_actions(actions_taken, violations)

        return actions_taken

    def _optimize_cache(self, metrics: Any) -> str | None:
        """Heal cache issues by resizing or clearing."""
        # Get current stats from hasher directly
        stats = self.hasher.stats()
        if not isinstance(stats, dict):
            stats = {}

        # Case 1: Hit rate critically low (< 10%) but many entries
        # Indicates cache keys might be stale or invalid for the current environment
        cache_hit_rate = getattr(metrics, "cache_hit_rate", 0.0)
        if cache_hit_rate < 10.0 and stats.get("entries", 0) > 50:
            logger.warning(f"Cache hit rate critically low ({cache_hit_rate}%). Clearing cache for self-healing.")
            self.hasher.clear()
            return "CACHE_CLEARED (Critical low hit rate)"

        # Case 2: Hit rate below threshold (70%)
        # Simple action: Double the max entries to allow more files to be cached
        if cache_hit_rate < 70.0:
            old_max = getattr(self.hasher, "max_entries", 1000)
            new_max = old_max * 2
            # Cap at 100,000
            if new_max > 100_000:
                new_max = 100_000

            if new_max > old_max:
                self.hasher.max_entries = new_max
                logger.info(f"Increasing cache size for self-healing: {old_max} -> {new_max}")
                return f"CACHE_RESIZED ({old_max} -> {new_max})"

        return None

    def _adjust_token_limits(self, metrics: Any) -> str | None:
        """Throttling or expanding token budget based on usage."""
        budget = get_token_budget()
        status = budget.get_status()

        # If we are using > 80% of total budget, we should throttle
        if status.used > (status.limit * 0.8):
            # Dynamic Throttling: Lower the limit by 20% to force cost-saving behavior
            new_limit = max(1, int(status.limit * 0.8))
            budget.set_limit(new_limit)
            logger.warning(f"Throttling token budget for self-healing: {status.limit} -> {new_limit}")
            return f"TOKEN_THROTTLING_ACTIVE (Limit reduced to {new_limit})"

        return "TOKEN_USAGE_LOGGED (Informational)"

    def _handle_hashing_high(self, metrics: Any) -> str | None:
        """Handle high hashing ratio by adjusting denylists or disabling hash checks."""
        # This is a placeholder for actual denylist adjustment logic
        # In Phase 12, we just log the intent.
        logger.info("High hashing ratio detected. Suggesting denylist optimization.")
        return "HASHING_OPTIMIZATION_SUGGESTED"

    def _handle_p95_regression(self, metrics: Any) -> str | None:
        """Handle P95 regressions by increasing timeouts or simplifying agent tasks."""
        # Example action: Increase global agent timeout if stored in config
        logger.info("P95 regression detected. Monitoring for persistent trend.")
        return "P95_MONITORING_ACTIVE"

    def _log_actions(self, actions: list[str], violations: list[str]) -> None:
        """Persist healing actions to log file."""
        import datetime

        entry = {"timestamp": datetime.datetime.now().isoformat(), "violations": violations, "actions": actions}

        try:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry) + "\n")
        except Exception as e:
            logger.error(f"Failed to log governance actions: {e}")


# Singleton instance
_handler = None


def get_action_handler() -> GovernanceActionHandler:
    global _handler
    if _handler is None:
        _handler = GovernanceActionHandler()
    return _handler
