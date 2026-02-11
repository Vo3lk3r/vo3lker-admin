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
        if days <= 0:
            return []
        if not self.history_path.exists():
            return []

        entries = []
        try:
            data = json.loads(self.history_path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                return []
            runs = data.get("runs", [])
            if not isinstance(runs, list):
                return []
            runs = runs[-days:]

            for run in runs:
                if not isinstance(run, dict):
                    continue
                metrics = run.get("metrics", {})
                if not isinstance(metrics, dict):
                    metrics = {}
                timestamp = run.get("timestamp")
                if not isinstance(timestamp, str) or not timestamp:
                    timestamp = datetime.now().isoformat()
                violations = run.get("governance_violations", [])
                if not isinstance(violations, list):
                    violations = []
                observations = [str(v) for v in violations]

                # Global metrics entry
                entries.append(
                    FeedbackEntry(
                        source="performance_history",
                        identifier="global",
                        timestamp=timestamp,
                        status="warning" if observations else "success",
                        metrics=metrics,
                        observations=observations,
                    )
                )

                # Evaluator specific metrics if available
                eval_durations = metrics.get("evaluator_durations", {})
                if not isinstance(eval_durations, dict):
                    eval_durations = {}
                for eval_name, duration in eval_durations.items():
                    try:
                        duration_value = float(duration)
                    except (TypeError, ValueError):
                        duration_value = 0.0
                    entries.append(
                        FeedbackEntry(
                            source="performance_history",
                            identifier=f"evaluator:{eval_name}",
                            timestamp=timestamp,
                            metrics={"duration_seconds": duration_value},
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
                if not isinstance(data, dict):
                    return []
                # Extract metrics from summary
                metrics = data.get("metrics", {})
                if not isinstance(metrics, dict):
                    metrics = {}
                status_value = data.get("status")
                is_success = isinstance(status_value, str) and status_value.lower() in {"pass", "success"}
                entries.append(
                    FeedbackEntry(
                        source="evaluation",
                        identifier="summary",
                        status="success" if is_success else "failure",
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

        summary = {
            "total_entries": len(all_entries),
            "by_source": {
                "performance_history": len([e for e in all_entries if e.source == "performance_history"]),
                "evaluation": len([e for e in all_entries if e.source == "evaluation"]),
            },
            "by_status": {
                "success": len([e for e in all_entries if e.status == "success"]),
                "warning": len([e for e in all_entries if e.status == "warning"]),
                "failure": len([e for e in all_entries if e.status == "failure"]),
            },
        }
        return AggregatedFeedback(entries=all_entries, summary=summary)
