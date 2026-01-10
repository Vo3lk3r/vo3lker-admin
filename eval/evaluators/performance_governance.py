"""
Phase 8.2: PerformanceGovernanceEvaluator

Warn-only evaluator that detects performance regressions based on:
- Phase 7 metrics (verify time, hashing ratio, cache hit rate)
- Phase 8 metrics (evaluator durations)

Outputs:
- status: "pass" | "partial" (violations exist but don't fail)
- violations: list of detected issues
- recommendations: list of suggested actions

This evaluator never blocks; it's informational only.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


class PerformanceGovernanceEvaluator:
    """
    Evaluates performance metrics against governance triggers.

    Triggers (from Phase 7):
    - P95 regression: verify_total > 7-day avg * 1.5
    - Hashing high: hashing_seconds / verify_total > 60%
    - Cache low: cache_hit_rate < 70%
    """

    def __init__(self):
        """Initialize the performance governance evaluator."""
        self.name = "performance_governance"

    def evaluate(self, **kwargs: Any) -> dict:
        """
        Evaluate performance metrics for governance violations.

        This evaluator checks Phase 6D/7 performance metrics and reports
        violations without blocking. Status is always "pass" (compliant)
        or "partial" (violations exist, but warn-only).

        Args:
            **kwargs: Query data and response data (unused for now)
                      In future: could include metrics from evaluation context

        Returns:
            {
                "status": "pass" | "partial",
                "score": 0.0-1.0,
                "violations": [...],
                "recommendations": [...],
                "severity": "info" | "warning",
            }
        """

        # For Phase 8.1-8.2 (initial): return safe default
        # (No violations detected without access to 7-day history)
        # In Phase 8.3, we'll extend this to access performance_history.json

        return {
            "status": "pass",
            "score": 1.0,
            "violations": [],
            "recommendations": [],
            "severity": "info",
            "notes": "Phase 8.2: Baseline evaluator (full implementation in 8.3+)",
        }

    def _detect_p95_regression(self, verify_total: float, historical_avg: float) -> bool:
        """
        Detect P95 regression: verify_total > historical_avg * 1.5

        Args:
            verify_total: Current verify duration in seconds
            historical_avg: 7-day average in seconds

        Returns:
            True if regression detected
        """
        if historical_avg <= 0:
            return False
        return verify_total > (historical_avg * 1.5)

    def _detect_hashing_high(self, hashing_seconds: float, verify_total: float) -> bool:
        """
        Detect high hashing ratio: hashing_seconds / verify_total > 60%

        Args:
            hashing_seconds: Time spent on hashing
            verify_total: Total verification time

        Returns:
            True if hashing ratio is high
        """
        if verify_total <= 0:
            return False
        ratio = hashing_seconds / verify_total
        return ratio > 0.60

    def _detect_cache_low(self, cache_hit_rate: float) -> bool:
        """
        Detect low cache hit rate: cache_hit_rate < 70%

        Args:
            cache_hit_rate: Cache hit rate as percentage (0-1)

        Returns:
            True if cache hit rate is low
        """
        return cache_hit_rate < 0.70


__all__ = ["PerformanceGovernanceEvaluator"]
