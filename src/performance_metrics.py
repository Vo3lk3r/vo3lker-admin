"""
Performance metrics collection and governance for vo3lkr pipeline.

Minimal, actionable metrics for regression detection and optimization triggers.
"""

from __future__ import annotations

import json
import statistics
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any


def calculate_z_scores(values: list[float]) -> list[float]:
    """
    Calculate Z-scores for a list of values.
    Z = (x - mean) / std_dev
    """
    if len(values) < 2:
        return [0.0] * len(values)

    mean = statistics.mean(values)
    stdev = statistics.stdev(values)

    if stdev == 0:
        # If all values are same, current value is only anomaly if it's different
        return [0.0 if v == mean else 10.0 for v in values]

    return [(v - mean) / stdev for v in values]


def calculate_trend(y_values: list[float]) -> tuple[float, float, float]:
    """
    Calculate linear regression trend (slope, intercept, r_squared).
    Returns (slope, intercept, r_squared).
    """
    n = len(y_values)
    if n < 2:
        return 0.0, 0.0, 0.0

    x = list(range(n))
    sum_x = sum(x)
    sum_y = sum(y_values)
    sum_xx = sum(xi * xi for xi in x)
    sum_xy = sum(xi * yi for xi, yi in zip(x, y_values, strict=False))

    denominator = n * sum_xx - sum_x * sum_x
    if denominator == 0:
        return 0.0, 0.0, 0.0

    slope = (n * sum_xy - sum_x * sum_y) / denominator
    intercept = (sum_y - slope * sum_x) / n

    # Calculate R-squared
    y_mean = sum_y / n
    ss_tot = sum((yi - y_mean) ** 2 for yi in y_values)
    ss_res = sum((yi - (slope * xi + intercept)) ** 2 for xi, yi in zip(x, y_values, strict=False))

    r_squared = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0.0

    return slope, intercept, r_squared


@dataclass
class PerformanceMetrics:
    """Performance metrics for pipeline governance."""

    verify_total_seconds: float = 0.0
    hashing_seconds: float = 0.0
    files_hashed_count: int = 0
    cache_hit_rate: float = 0.0
    total_tokens: int = 0  # Phase 12.2: Track total token usage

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
            "total_tokens": self.total_tokens,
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
            total_tokens=data.get("total_tokens", 0),
        )


@dataclass
class GovernanceTriggers:
    """Governance triggers for performance optimization decisions."""

    p95_regression_threshold_percent: float = 50.0
    hashing_ratio_warning_percent: float = 5.0  # Align with AGENTS.md
    cache_hit_rate_warning_percent: float = 80.0  # Align with AGENTS.md
    trend_slope_warning_seconds_per_run: float = 0.1  # Warn if increasing by 0.1s per run
    token_limit_warning: int = 5000  # Phase 12.2: Warn if > 5000 tokens per run
    z_score_threshold: float = 2.0  # Phase 13.2: Flag runs > 2.0 std devs from mean

    def check_triggers(
        self, metrics: PerformanceMetrics, history: list[dict[str, Any]] | None = None
    ) -> dict[str, Any]:
        """
        Check if any governance triggers are violated.

        Returns dict with trigger status and recommendations.
        """
        triggers_violated = []
        recommendations = []
        forecast = {}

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

        # Trigger 4: Token usage high (Phase 12.2)
        if metrics.total_tokens > self.token_limit_warning:
            triggers_violated.append("TOKEN_USAGE_HIGH")
            recommendations.append(
                f"Token usage ({metrics.total_tokens}) exceeds warning limit ({self.token_limit_warning}). "
                "Consider optimizing prompts or enabling stricter caching."
            )

        # Trigger 3: P95 regression and Trends (if history provided)
        if history and len(history) >= 3:
            verify_times = [run.get("metrics", {}).get("verify_total_seconds", 0.0) for run in history]

            # P95 Regression (last 7 runs)
            if len(verify_times) >= 7:
                avg_p95 = sum(sorted(verify_times[-7:])[-2:]) / 2  # Simple P95 proxy
                if metrics.verify_total_seconds > avg_p95 * (1 + self.p95_regression_threshold_percent / 100):
                    triggers_violated.append("P95_REGRESSION")
                    recommendations.append(
                        f"Verify runtime {metrics.verify_total_seconds:.1f}s exceeds p95 baseline {avg_p95:.1f}s by >{self.p95_regression_threshold_percent}%."
                    )

            # Phase 10.1: Trend Analysis
            slope, intercept, r_squared = calculate_trend(verify_times + [metrics.verify_total_seconds])
            forecast["slope"] = round(slope, 3)
            forecast["r_squared"] = round(r_squared, 3)

            if slope > self.trend_slope_warning_seconds_per_run and r_squared > 0.5:
                triggers_violated.append("PERFORMANCE_TREND_UPWARD")

                # Phase 10.2: Predictive Alerting
                runs_to_budget = (15.0 - metrics.verify_total_seconds) / slope
                if 0 < runs_to_budget < 7:
                    triggers_violated.append("PREDICTIVE_BUDGET_EXCEEDED")
                    recommendations.append(
                        f"CRITICAL: Budget (15s) will be exceeded in ~{runs_to_budget:.1f} runs if trend continues!"
                    )
                else:
                    recommendations.append(
                        f"Performance is degrading (+{slope:.3f}s/run, R²={r_squared:.2f}). "
                        f"Predicted to exceed 15s budget in {max(0, runs_to_budget):.1f} runs."
                    )

            # Phase 13.2: Anomaly Detection (Z-Score)
            if len(verify_times) >= 3:
                z_scores = calculate_z_scores(verify_times + [metrics.verify_total_seconds])
                current_z = z_scores[-1]
                forecast["z_score"] = round(current_z, 2)

                if abs(current_z) > self.z_score_threshold:
                    triggers_violated.append("ANOMALY_DETECTED")
                    direction = "high" if current_z > 0 else "low"
                    recommendations.append(
                        f"Performance anomaly detected: Current run is {abs(current_z):.1f}σ {direction}er than mean (threshold: {self.z_score_threshold}σ)."
                    )

        return {
            "triggers_violated": triggers_violated,
            "recommendations": recommendations,
            "forecast": forecast,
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
                trend_slope_warning_seconds_per_run=triggers.get("trend_slope_warning_seconds_per_run", 0.1),
                z_score_threshold=triggers.get("z_score_threshold", 2.0),
                token_limit_warning=triggers.get("token_limit_warning", 5000),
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


_performance_tracker: PerformanceTracker | None = None


class MetricsEngine:
    """
    PHASE 131: MetricsEngine for architectural analysis.
    Aggregates performance data for NAS and optimization triggers.
    """

    def __init__(self, history_path: Path | None = None):
        self.history_path = history_path or Path("output/performance_history.json")

    async def get_aggregated_metrics(self) -> dict[str, Any]:
        """
        Aggregate metrics from history for architectural analysis.
        PHASE 131: Includes per-agent breakdowns.
        """
        history = load_performance_history(self.history_path, days=30)

        aggregated = {
            "agents": {},
            "global": {
                "total_runs": len(history),
                "p95_latency": 0.0,
                "avg_success_rate": 0.0,
            },
        }

        if not history:
            return aggregated

        # 1. Global Stats
        eval_times = [run.get("metrics", {}).get("eval_seconds", 0.0) for run in history if "metrics" in run]
        if eval_times:
            aggregated["global"]["p95_latency"] = sorted(eval_times)[int(len(eval_times) * 0.95)]
            aggregated["global"]["avg_success_rate"] = statistics.mean(
                [run.get("metrics", {}).get("eval_pass_rate", 0.0) for run in history if "metrics" in run]
            )

        # 2. Per-Agent Stats (if available in history)
        # History format: [{"metrics": {"evaluator_durations": {"AgentA": 1.2, ...}}, ...}]
        agent_data = {}
        for run in history:
            durations = run.get("metrics", {}).get("evaluator_durations", {})
            for agent_name, duration in durations.items():
                if agent_name not in agent_data:
                    agent_data[agent_name] = {"durations": [], "successes": 0, "total": 0}
                agent_data[agent_name]["durations"].append(duration)
                # Assume success if no specific agent failure in run (simplified for Phase 131)
                agent_data[agent_name]["total"] += 1
                if run.get("metrics", {}).get("eval_pass_rate", 1.0) > 0.5:
                    agent_data[agent_name]["successes"] += 1

        for agent_name, data in agent_data.items():
            if data["durations"]:
                p95 = sorted(data["durations"])[int(len(data["durations"]) * 0.95)]
                avg_rate = data["successes"] / data["total"]
                aggregated["agents"][agent_name] = {
                    "p95_latency": round(p95, 3),
                    "success_rate": round(avg_rate, 2),
                    "run_count": data["total"],
                }

        return aggregated


def get_metrics_engine() -> MetricsEngine:
    """Factory for MetricsEngine singleton (simulated)."""
    return MetricsEngine()


def get_performance_tracker() -> PerformanceTracker:
    """Singleton factory for PerformanceTracker."""
    global _performance_tracker
    if _performance_tracker is None:
        _performance_tracker = PerformanceTracker("global_tracker")
    return _performance_tracker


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
    """Append current metrics to performance history, run governance and trigger healing."""
    history_path.parent.mkdir(parents=True, exist_ok=True)

    history_runs = []
    if history_path.exists():
        try:
            data = json.loads(history_path.read_text(encoding="utf-8"))
            history_runs = data.get("runs", [])
        except Exception:
            history_runs = []

    # Check triggers
    triggers = GovernanceTriggers()
    governance_status = triggers.check_triggers(metrics, history=history_runs)

    # Phase 12.1: Self-Healing Actions
    actions_taken = []
    if governance_status.get("optimize_now"):
        from src.governance_actions import get_action_handler

        handler = get_action_handler()
        actions_taken = handler.handle_violations(governance_status["triggers_violated"], metrics)

    # Append current run
    current_run = {
        "timestamp": datetime.now().isoformat(),
        "metrics": metrics.to_dict(),
        "governance": governance_status,
        "governance_violations": governance_status["triggers_violated"],
        "healing_actions": actions_taken,
    }
    history_runs.append(current_run)

    # Keep last 30 days only (rolling window)
    if len(history_runs) > 30:
        history_runs = history_runs[-30:]

    output = {
        "schema_version": "1.1",
        "last_updated": datetime.now().isoformat(),
        "runs": history_runs,
    }

    history_path.write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


__all__ = [
    "PerformanceMetrics",
    "GovernanceTriggers",
    "PerformanceTracker",
    "MetricsEngine",
    "get_metrics_engine",
    "get_performance_tracker",
    "write_performance_summary",
    "load_performance_history",
    "append_to_history",
]
