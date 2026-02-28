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

DEFAULT_THRESHOLDS = {
    "p95_regression_multiplier": 1.5,
    "hashing_ratio_max": 0.60,
    "cache_hit_rate_min": 0.70,
}


class PerformanceGovernanceEvaluator:
    """
    Evaluates performance metrics against governance triggers.

    Triggers (from Phase 7):
    - P95 regression: verify_total > 7-day avg * 1.5
    - Hashing high: hashing_seconds / verify_total > 60%
    - Cache low: cache_hit_rate < 70%
    """

    def __init__(
        self,
        metrics_path: Path | None = None,
        history_path: Path | None = None,
        system_metrics: dict[str, Any] | None = None,
        strict_mode: bool = False,
        thresholds: dict[str, float] | None = None,
        thresholds_path: Path | None = None,
        thresholds_profile: str = "default",
    ):
        """
        Initialize the performance governance evaluator.

        Args:
            metrics_path: Path to current PERFORMANCE_SUMMARY.json (legacy)
            history_path: Path to performance_history.json
            system_metrics: Dictionary containing current system metrics
        """
        self.name = "performance_governance"
        self.metrics_path = metrics_path
        self.history_path = history_path
        self.system_metrics = system_metrics
        self.strict_mode = strict_mode
        self.thresholds = self._resolve_thresholds(
            thresholds=thresholds,
            thresholds_path=thresholds_path,
            thresholds_profile=thresholds_profile,
        )

    def __call__(self, **kwargs: Any) -> dict:
        """Alias for evaluate() to support Azure AI Eval SDK."""
        return self.evaluate(**kwargs)

    def evaluate(self, **kwargs: Any) -> dict:
        """
        Evaluate performance metrics for governance violations.

        Integrated with SharedStateManager for real-time metric retrieval.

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

        # Load Shared State (Phase 3 Integration)
        self._check_shared_state(violations, recommendations)

        # Load current metrics
        metrics = self._load_current_metrics()

        if metrics:
            verify_total = metrics.get("verify_total_seconds", 0.0)
            hashing_seconds = metrics.get("hashing_seconds", 0.0)
            cache_hit_rate = metrics.get("cache_hit_rate", 0.0)

            # Check Hashing Ratio
            if self._detect_hashing_high(hashing_seconds, verify_total):
                violations.append("HASHING_RATIO_HIGH")
                ratio_pct = (hashing_seconds / verify_total * 100.0) if verify_total > 0 else 0.0
                recommendations.append(
                    (
                        f"Hashing ratio {ratio_pct:.1f}% > "
                        f"{self.thresholds['hashing_ratio_max'] * 100.0:.1f}% "
                        f"(verify={verify_total}s, hash={hashing_seconds}s). Optimize denylist."
                    )
                )

            # Check Cache Hit Rate
            if self._detect_cache_low(cache_hit_rate):
                violations.append("CACHE_HIT_RATE_LOW")
                recommendations.append(
                    (
                        f"Cache hit rate {cache_hit_rate * 100.0:.1f}% < "
                        f"{self.thresholds['cache_hit_rate_min'] * 100.0:.1f}%. "
                        "Check cache invalidation logic."
                    )
                )

            # Check P95 Regression (if history available)
            historical_avg = self._calculate_historical_avg()
            if historical_avg > 0 and self._detect_p95_regression(verify_total, historical_avg):
                violations.append("P95_REGRESSION")
                recommendations.append(
                    (
                        f"Regression detected: {verify_total}s > "
                        f"{self.thresholds['p95_regression_multiplier']:.2f}x 7-day avg ({historical_avg:.2f}s)."
                    )
                )

        status = "partial" if violations else "pass"
        severity = "warning" if violations else "info"

        if self.strict_mode and violations:
            status = "fail"
            severity = "critical"

        return {
            "status": status,
            "score": 1.0 if not violations else (0.0 if self.strict_mode else 0.5),
            "violations": violations,
            "recommendations": recommendations,
            "severity": severity,
            "notes": "Phase 8.3: Regression detection active",
        }

    def _check_shared_state(self, violations: list[str], recommendations: list[str]) -> None:
        """Check SharedStateManager for cross-agent governance violations."""
        try:
            # Lazy import to avoid circular dependencies
            from src.shared_state import SharedStateManager

            # 1. Determine path
            state_path = None
            if self.metrics_path:
                state_path = self.metrics_path.parent / "shared_state.json"

            if not state_path or not state_path.exists():
                # Try relative to CWD if metrics_path not set
                candidate = Path("output/shared_state.json")
                if candidate.exists():
                    state_path = candidate
                else:
                    return

            # 2. Load State
            state = SharedStateManager()
            state.load_from_file(state_path)

            # 3. Governance Checks

            # Check Compliance Agent Status
            comp_status = state.get("compliance.status")
            if comp_status and comp_status != "success":
                violations.append("COMPLIANCE_AGENT_FAILED")
                recommendations.append(f"Compliance Agent failed (status={comp_status}). Check compliance logs.")

            # Check Autopilot Skips
            skipped = state.get("autopilot.files_skipped", 0)
            if isinstance(skipped, int) and skipped > 0:
                recommendations.append(f"Autopilot skipped {skipped} files. Verify input quality.")

        except Exception as e:
            logger.warning(f"Failed to check shared state: {e}")

    def _load_current_metrics(self) -> dict[str, Any] | None:
        """Load current metrics from system_metrics or file."""
        if self.system_metrics:
            return self.system_metrics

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
        return verify_total > (historical_avg * self.thresholds["p95_regression_multiplier"])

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
        return ratio > self.thresholds["hashing_ratio_max"]

    def _detect_cache_low(self, cache_hit_rate: float) -> bool:
        """
        Detect low cache hit rate: cache_hit_rate < 70%

        Args:
            cache_hit_rate: Cache hit rate as percentage (0-1)

        Returns:
            True if cache hit rate is low
        """
        return cache_hit_rate < self.thresholds["cache_hit_rate_min"]

    def _resolve_thresholds(
        self,
        *,
        thresholds: dict[str, float] | None,
        thresholds_path: Path | None,
        thresholds_profile: str,
    ) -> dict[str, float]:
        """Resolve thresholds from defaults, optional profile file, and explicit overrides."""
        resolved: dict[str, float] = dict(DEFAULT_THRESHOLDS)

        if thresholds_path and thresholds_path.exists():
            try:
                data = json.loads(thresholds_path.read_text(encoding="utf-8"))
                profiles = data.get("profiles", {})
                profile_cfg = profiles.get(thresholds_profile, {})
                for key in DEFAULT_THRESHOLDS:
                    if key in profile_cfg:
                        resolved[key] = float(profile_cfg[key])
            except Exception as e:
                logger.warning(f"Failed to load thresholds from {thresholds_path}: {e}")

        if thresholds:
            for key in DEFAULT_THRESHOLDS:
                if key in thresholds:
                    resolved[key] = float(thresholds[key])

        return resolved


__all__ = ["PerformanceGovernanceEvaluator"]
