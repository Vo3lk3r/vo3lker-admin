"""
Performance metrics collection and governance for vo3lkr pipeline.

Minimal, actionable metrics for regression detection and optimization triggers.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any


@dataclass
class PerformanceMetrics:
    """Performance metrics for pipeline governance."""

    verify_total_seconds: float = 0.0
    hashing_seconds: float = 0.0
    files_hashed_count: int = 0
    cache_hit_rate: float = 0.0

    # Optional extended metrics
    eval_seconds: float = 0.0
    tests_seconds: float = 0.0
    audit_seconds: float = 0.0
    evaluator_durations: dict[str, float] = field(default_factory=dict)

    # Derived metrics (calculated on-demand)
    hashing_ratio_percent: float = field(init=False, default=0.0)
    files_per_second: float = field(init=False, default=0.0)

    def __post_init__(self) -> None:
        """Calculate derived metrics."""
        if self.verify_total_seconds > 0:
            self.hashing_ratio_percent = (self.hashing_seconds / self.verify_total_seconds) * 100.0
        else:
            self.hashing_ratio_percent = 0.0

        if self.hashing_seconds > 0 and self.files_hashed_count > 0:
            self.files_per_second = self.files_hashed_count / self.hashing_seconds
        else:
            self.files_per_second = 0.0

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "verify_total_seconds": round(self.verify_total_seconds, 3),
            "hashing_seconds": round(self.hashing_seconds, 3),
            "files_hashed_count": self.files_hashed_count,
            "cache_hit_rate": round(self.cache_hit_rate, 2),
            "eval_seconds": round(self.eval_seconds, 3),
            "tests_seconds": round(self.tests_seconds, 3),
            "audit_seconds": round(self.audit_seconds, 3),
            "evaluator_durations": self.evaluator_durations,
            "hashing_ratio_percent": round(self.hashing_ratio_percent, 1),
            "files_per_second": round(self.files_per_second, 1),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PerformanceMetrics:
        """Create from dictionary."""
        return cls(
            verify_total_seconds=data.get("verify_total_seconds", 0.0),
            hashing_seconds=data.get("hashing_seconds", 0.0),
            files_hashed_count=data.get("files_hashed_count", 0),
            cache_hit_rate=data.get("cache_hit_rate", 0.0),
            eval_seconds=data.get("eval_seconds", 0.0),
            tests_seconds=data.get("tests_seconds", 0.0),
            audit_seconds=data.get("audit_seconds", 0.0),
            evaluator_durations=data.get("evaluator_durations", {}),
        )


@dataclass
class GovernanceTriggers:
    """Governance triggers for performance optimization decisions."""

    p95_regression_threshold_percent: float = 50.0
    hashing_ratio_warning_percent: float = 60.0
    cache_hit_rate_warning_percent: float = 70.0

    def check_triggers(self, metrics: PerformanceMetrics, p95_history: list[float] | None = None) -> dict[str, Any]:
        """
        Check if any governance triggers are violated.

        Returns dict with trigger status and recommendations.
        """
        triggers_violated = []
        recommendations = []

        # Trigger 1: Hashing ratio too high
        if metrics.hashing_ratio_percent > self.hashing_ratio_warning_percent:
            triggers_violated.append("HASHING_RATIO_HIGH")
            recommendations.append(
                f"Hashing takes {metrics.hashing_ratio_percent:.1f}% of verify time (threshold: {self.hashing_ratio_warning_percent}%). "
                "Consider: better denylist, hash cache optimization, or parallel hashing."
            )

        # Trigger 2: Cache hit rate too low
        if 0 < metrics.cache_hit_rate < self.cache_hit_rate_warning_percent:
            triggers_violated.append("CACHE_HIT_RATE_LOW")
            recommendations.append(
                f"Cache hit rate {metrics.cache_hit_rate:.1f}% below threshold ({self.cache_hit_rate_warning_percent}%). "
                "Check cache invalidation logic (mtime+size+path key stability)."
            )

        # Trigger 3: P95 regression (if history provided)
        if p95_history and len(p95_history) >= 7:
            avg_p95 = sum(p95_history[-7:]) / 7
            if metrics.verify_total_seconds > avg_p95 * (1 + self.p95_regression_threshold_percent / 100):
                triggers_violated.append("P95_REGRESSION")
                recommendations.append(
                    f"Verify runtime {metrics.verify_total_seconds:.1f}s exceeds 7-day p95 average {avg_p95:.1f}s by >{self.p95_regression_threshold_percent}%. "
                    "Investigate recent changes."
                )

        return {
            "triggers_violated": triggers_violated,
            "recommendations": recommendations,
            "optimize_now": len(triggers_violated) > 0,
        }

    @classmethod
    def from_budget_file(cls, budget_path: Path) -> GovernanceTriggers:
        """Load governance triggers from performance_budgets.json."""
        try:
            data = json.loads(budget_path.read_text(encoding="utf-8"))
            triggers = data.get("governance_triggers", {})
            return cls(
                p95_regression_threshold_percent=triggers.get("p95_regression_threshold_percent", 50.0),
                hashing_ratio_warning_percent=triggers.get("hashing_ratio_warning_percent", 60.0),
                cache_hit_rate_warning_percent=triggers.get("cache_hit_rate_warning_percent", 70.0),
            )
        except Exception:
            return cls()


class PerformanceTracker:
    """Context manager for tracking performance metrics."""

    def __init__(self, name: str):
        self.name = name
        self.start_time: float = 0.0
        self.end_time: float = 0.0
        self.duration: float = 0.0

    def __enter__(self) -> PerformanceTracker:
        self.start_time = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.end_time = time.perf_counter()
        self.duration = self.end_time - self.start_time


def write_performance_summary(
    metrics: PerformanceMetrics, output_path: Path, triggers: GovernanceTriggers | None = None
) -> None:
    """Write performance metrics to JSON summary file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    summary = {
        "schema_version": "1.1",
        "generated_at": datetime.now().isoformat(),
        "metrics": metrics.to_dict(),
    }

    if triggers:
        trigger_status = triggers.check_triggers(metrics)
        summary["governance"] = trigger_status

    output_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def load_performance_history(history_path: Path, days: int = 7) -> list[dict[str, Any]]:
    """Load performance history from nightly runs (last N days)."""
    if not history_path.exists():
        return []

    try:
        data = json.loads(history_path.read_text(encoding="utf-8"))
        history = data.get("runs", [])
        # Return last N days
        return history[-days:] if len(history) > days else history
    except Exception:
        return []


def append_to_history(history_path: Path, metrics: PerformanceMetrics) -> None:
    """Append current metrics to performance history."""
    history_path.parent.mkdir(parents=True, exist_ok=True)

    history = []
    if history_path.exists():
        try:
            data = json.loads(history_path.read_text(encoding="utf-8"))
            history = data.get("runs", [])
        except Exception:
            history = []

    # Append current run
    history.append(
        {
            "timestamp": datetime.now().isoformat(),
            "metrics": metrics.to_dict(),
        }
    )

    # Keep last 30 days only (rolling window)
    if len(history) > 30:
        history = history[-30:]

    output = {
        "schema_version": "1.0",
        "last_updated": datetime.now().isoformat(),
        "runs": history,
    }

    history_path.write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


__all__ = [
    "PerformanceMetrics",
    "GovernanceTriggers",
    "PerformanceTracker",
    "write_performance_summary",
    "load_performance_history",
    "append_to_history",
]
