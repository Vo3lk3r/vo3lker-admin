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

import json
import logging
from pathlib import Path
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

    def __init__(self, metrics_path: Path | None = None, history_path: Path | None = None):
        """
        Initialize the performance governance evaluator.

        Args:
            metrics_path: Path to current PERFORMANCE_SUMMARY.json
            history_path: Path to performance_history.json
        """
        self.name = "performance_governance"
        self.metrics_path = metrics_path
        self.history_path = history_path

    def __call__(self, **kwargs: Any) -> dict:
        """Alias for evaluate() to support Azure AI Eval SDK."""
        return self.evaluate(**kwargs)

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
        violations = []
        recommendations = []

        # Load current metrics
        metrics = self._load_current_metrics()

        if metrics:
            verify_total = metrics.get("verify_total_seconds", 0.0)
            hashing_seconds = metrics.get("hashing_seconds", 0.0)
            cache_hit_rate = metrics.get("cache_hit_rate", 0.0)

            # Check Hashing Ratio
            if self._detect_hashing_high(hashing_seconds, verify_total):
                violations.append("HASHING_RATIO_HIGH")
                recommendations.append(
                    f"Hashing ratio > 60% (verify={verify_total}s, hash={hashing_seconds}s). Optimize denylist."
                )

            # Check Cache Hit Rate
            if self._detect_cache_low(cache_hit_rate):
                violations.append("CACHE_HIT_RATE_LOW")
                recommendations.append(f"Cache hit rate {cache_hit_rate}% < 70%. Check cache invalidation logic.")

            # Check P95 Regression (if history available)
            historical_avg = self._calculate_historical_avg()
            if historical_avg > 0 and self._detect_p95_regression(verify_total, historical_avg):
                violations.append("P95_REGRESSION")
                recommendations.append(
                    f"Regression detected: {verify_total}s > 1.5x 7-day avg ({historical_avg:.2f}s)."
                )

        status = "partial" if violations else "pass"
        severity = "warning" if violations else "info"

        return {
            "status": status,
            "score": 1.0 if not violations else 0.5,
            "violations": violations,
            "recommendations": recommendations,
            "severity": severity,
            "notes": "Phase 8.3: Regression detection active (warn-only)",
        }

    def _load_current_metrics(self) -> dict[str, Any] | None:
        """Load current metrics from file."""
        if not self.metrics_path or not self.metrics_path.exists():
            return None
        try:
            data = json.loads(self.metrics_path.read_text(encoding="utf-8"))
            return data.get("metrics", {})
        except Exception as e:
            logger.warning(f"Failed to load metrics from {self.metrics_path}: {e}")
            return None

    def _calculate_historical_avg(self) -> float:
        """Calculate 7-day average verify time from history."""
        if not self.history_path or not self.history_path.exists():
            return 0.0

        try:
            data = json.loads(self.history_path.read_text(encoding="utf-8"))
            runs = data.get("runs", [])
            if not runs:
                return 0.0

            # Get last 7 days
            recent_runs = runs[-7:]
            totals = [r.get("metrics", {}).get("verify_total_seconds", 0.0) for r in recent_runs]
            totals = [t for t in totals if t > 0]

            if not totals:
                return 0.0

            return sum(totals) / len(totals)
        except Exception as e:
            logger.warning(f"Failed to load history from {self.history_path}: {e}")
            return 0.0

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
