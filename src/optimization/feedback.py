from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any


@dataclass
class FeedbackEntry:
    """A single feedback entry for an agent or process."""

    source: str  # e.g., "performance_metrics", "evaluation", "runtime"
    identifier: str  # e.g., agent name, workflow ID
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    status: str = "success"  # success, failure, warning
    metrics: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)
    observations: list[str] = field(default_factory=list)


@dataclass
class AggregatedFeedback:
    """Aggregated feedback for analysis."""

    entries: list[FeedbackEntry] = field(default_factory=list)
    summary: dict[str, Any] = field(default_factory=dict)


class FeedbackCollector:
    """Collects and aggregates feedback from various sources."""

    def __init__(self, history_path: Path | None = None, eval_results_path: Path | None = None):
        self.history_path = history_path or Path("output/performance_history.json")
        self.eval_results_path = eval_results_path or Path("eval/results")
        self.entries: list[FeedbackEntry] = []

    def collect_from_performance_history(self, days: int = 7) -> list[FeedbackEntry]:
        """Collect feedback from performance history runs."""
        if not self.history_path.exists():
            return []

        entries = []
        try:
            data = json.loads(self.history_path.read_text(encoding="utf-8"))
            runs = data.get("runs", [])[-days:]

            for run in runs:
                metrics = run.get("metrics", {})
                timestamp = run.get("timestamp")
                violations = run.get("governance_violations", [])

                # Global metrics entry
                entries.append(
                    FeedbackEntry(
                        source="performance_history",
                        identifier="global",
                        timestamp=timestamp,
                        status="warning" if violations else "success",
                        metrics=metrics,
                        observations=violations,
                    )
                )

                # Evaluator specific metrics if available
                eval_durations = metrics.get("evaluator_durations", {})
                for eval_name, duration in eval_durations.items():
                    entries.append(
                        FeedbackEntry(
                            source="performance_history",
                            identifier=f"evaluator:{eval_name}",
                            timestamp=timestamp,
                            metrics={"duration_seconds": duration},
                        )
                    )
        except Exception:
            # Silently fail for now, or log
            pass

        return entries

    def collect_from_evaluation_results(self) -> list[FeedbackEntry]:
        """Collect feedback from evaluation results."""
        if not self.eval_results_path.exists():
            return []

        entries = []
        try:
            # Find evaluation_summary.json or individual result files
            summary_file = self.eval_results_path / "evaluation_summary.json"
            if summary_file.exists():
                data = json.loads(summary_file.read_text(encoding="utf-8"))
                # Extract metrics from summary
                metrics = data.get("metrics", {})
                entries.append(
                    FeedbackEntry(
                        source="evaluation",
                        identifier="summary",
                        status="success" if data.get("status") == "pass" else "failure",
                        metrics=metrics,
                    )
                )
        except Exception:
            pass

        return entries

    def collect_all(self) -> AggregatedFeedback:
        """Collect feedback from all available sources."""
        perf_entries = self.collect_from_performance_history()
        eval_entries = self.collect_from_evaluation_results()

        all_entries = perf_entries + eval_entries
        self.entries = all_entries

        return AggregatedFeedback(entries=all_entries)
