from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from src.optimization.feedback import AggregatedFeedback, FeedbackEntry


@dataclass
class OptimizationSuggestion:
    """A suggestion for optimizing the system."""

    target: str  # e.g., "agent:compliance", "system:hashing"
    action: str  # e.g., "increase_timeout", "reduce_tokens", "optimize_cache"
    reason: str
    priority: str = "medium"  # low, medium, high
    current_value: Any = None
    suggested_value: Any = None
    metadata: dict[str, Any] = field(default_factory=dict)


class OptimizationEngine:
    """Analyzes feedback and generates optimization suggestions."""

    def __init__(self, thresholds: dict[str, Any] | None = None):
        self.thresholds = thresholds or {
            "max_avg_latency_seconds": 10.0,
            "min_pass_rate": 0.8,
            "max_token_usage": 5000,
            "hashing_ratio_limit": 5.0,
        }

    def analyze(self, feedback: AggregatedFeedback) -> list[OptimizationSuggestion]:
        """Analyze feedback and return a list of suggestions."""
        suggestions = []

        # 1. Analyze global performance
        global_entries = [e for e in feedback.entries if e.identifier == "global"]
        if global_entries:
            self._analyze_global_performance(global_entries, suggestions)

        # 2. Analyze evaluator performance
        evaluator_entries = [e for e in feedback.entries if e.identifier.startswith("evaluator:")]
        if evaluator_entries:
            self._analyze_evaluator_performance(evaluator_entries, suggestions)

        # 3. Analyze evaluation results
        eval_summary = [e for e in feedback.entries if e.source == "evaluation" and e.identifier == "summary"]
        if eval_summary:
            self._analyze_evaluation_results(eval_summary, suggestions)

        return suggestions

    def _analyze_global_performance(self, entries: list[FeedbackEntry], suggestions: list[OptimizationSuggestion]):
        """Analyze global performance trends."""
        if not entries:
            return

        # Check hashing ratio
        hashing_ratios = [e.metrics.get("hashing_ratio_percent", 0.0) for e in entries]
        avg_hashing_ratio = sum(hashing_ratios) / len(hashing_ratios)

        if avg_hashing_ratio > self.thresholds["hashing_ratio_limit"]:
            suggestions.append(
                OptimizationSuggestion(
                    target="system:hashing",
                    action="optimize_cache",
                    reason=f"Average hashing ratio ({avg_hashing_ratio:.1f}%) exceeds limit ({self.thresholds['hashing_ratio_limit']}%).",
                    priority="high",
                    current_value=avg_hashing_ratio,
                    suggested_value=self.thresholds["hashing_ratio_limit"],
                )
            )

        # Check token usage
        token_usages = [e.metrics.get("total_tokens", 0) for e in entries]
        avg_tokens = sum(token_usages) / len(token_usages)

        if avg_tokens > self.thresholds["max_token_usage"]:
            suggestions.append(
                OptimizationSuggestion(
                    target="system:llm",
                    action="optimize_prompts",
                    reason=f"Average token usage ({avg_tokens:.0f}) exceeds limit ({self.thresholds['max_token_usage']}).",
                    priority="medium",
                    current_value=avg_tokens,
                    suggested_value=self.thresholds["max_token_usage"],
                )
            )

    def _analyze_evaluator_performance(self, entries: list[FeedbackEntry], suggestions: list[OptimizationSuggestion]):
        """Analyze individual evaluator performance."""
        # Group by evaluator
        by_evaluator: dict[str, list[float]] = {}
        for entry in entries:
            eval_name = entry.identifier.split(":", 1)[1]
            duration = entry.metrics.get("duration_seconds", 0.0)
            if eval_name not in by_evaluator:
                by_evaluator[eval_name] = []
            by_evaluator[eval_name].append(duration)

        for eval_name, durations in by_evaluator.items():
            avg_duration = sum(durations) / len(durations)
            if avg_duration > 5.0:  # Hardcoded threshold for evaluators
                suggestions.append(
                    OptimizationSuggestion(
                        target=f"evaluator:{eval_name}",
                        action="optimize_logic",
                        reason=f"Evaluator '{eval_name}' is slow (avg {avg_duration:.2f}s).",
                        priority="low",
                        current_value=avg_duration,
                    )
                )

    def _analyze_evaluation_results(self, entries: list[FeedbackEntry], suggestions: list[OptimizationSuggestion]):
        """Analyze evaluation pass rates."""
        for entry in entries:
            pass_rate = entry.metrics.get("pass_rate", 0.0)
            if pass_rate < self.thresholds["min_pass_rate"] * 100:
                suggestions.append(
                    OptimizationSuggestion(
                        target="system:evaluation",
                        action="review_prompts",
                        reason=f"Evaluation pass rate ({pass_rate:.1f}%) is below target ({self.thresholds['min_pass_rate'] * 100}%).",
                        priority="high",
                        current_value=pass_rate,
                        suggested_value=self.thresholds["min_pass_rate"] * 100,
                    )
                )
