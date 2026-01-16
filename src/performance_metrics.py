"""
Performance metrics tracking and history management.

This module provides classes and functions for tracking performance metrics
across test runs, maintaining a rolling 30-day history, and loading historical data.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any


@dataclass
class PerformanceMetrics:
    """Performance metrics for a single run.

    Tracks verification, hashing, evaluation, and test execution times.
    """

    verify_total_seconds: float
    hashing_seconds: float
    files_hashed_count: int
    cache_hit_rate: float
    eval_seconds: float = 0.0
    tests_seconds: float = 0.0
    audit_seconds: float = 0.0
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> dict[str, Any]:
        """Convert metrics to dictionary format.

        Returns:
            Dictionary with all metric fields and computed ratios.
        """
        hashing_ratio = (
            (self.hashing_seconds / self.verify_total_seconds * 100) if self.verify_total_seconds > 0 else 0.0
        )

        return {
            "timestamp": self.timestamp,
            "verify_total_seconds": self.verify_total_seconds,
            "hashing_seconds": self.hashing_seconds,
            "hashing_ratio_percent": round(hashing_ratio, 2),
            "files_hashed_count": self.files_hashed_count,
            "cache_hit_rate": self.cache_hit_rate,
            "eval_seconds": self.eval_seconds,
            "tests_seconds": self.tests_seconds,
            "audit_seconds": self.audit_seconds,
        }


def append_to_history(history_path: Path, metrics: PerformanceMetrics, max_entries: int = 30) -> None:
    """Append metrics to performance history file.

    Maintains a rolling window of the last `max_entries` runs.

    Args:
        history_path: Path to history JSON file
        metrics: Performance metrics to append
        max_entries: Maximum number of entries to keep (default: 30)
    """
    # Load existing history or create new
    if history_path.exists():
        history_data = json.loads(history_path.read_text(encoding="utf-8"))
        runs = history_data.get("runs", [])
    else:
        runs = []

    # Append new run with metrics nested under "metrics" key
    new_run = {
        "timestamp": metrics.timestamp,
        "metrics": {
            "verify_total_seconds": metrics.verify_total_seconds,
            "hashing_seconds": metrics.hashing_seconds,
            "files_hashed_count": metrics.files_hashed_count,
            "cache_hit_rate": metrics.cache_hit_rate,
            "eval_seconds": metrics.eval_seconds,
            "tests_seconds": metrics.tests_seconds,
            "audit_seconds": metrics.audit_seconds,
        },
    }
    runs.append(new_run)

    # Enforce rolling window (keep last max_entries)
    if len(runs) > max_entries:
        runs = runs[-max_entries:]

    # Write updated history
    history_data = {"runs": runs}
    history_path.parent.mkdir(parents=True, exist_ok=True)
    history_path.write_text(json.dumps(history_data, indent=2), encoding="utf-8")


def load_performance_history(history_path: Path, days: int = 0) -> list[dict[str, Any]]:
    """Load performance history from JSON file.

    Args:
        history_path: Path to history JSON file
        days: Number of days to load (0 = all available)

    Returns:
        List of run dictionaries with metrics
    """
    if not history_path.exists():
        return []

    history_data = json.loads(history_path.read_text(encoding="utf-8"))
    runs = history_data.get("runs", [])

    # If days=0, return all runs
    if days == 0:
        return runs

    # Filter to last N days
    cutoff_date = datetime.now() - timedelta(days=days)
    filtered_runs = []

    for run in runs:
        timestamp_str = run.get("timestamp", "")
        if timestamp_str:
            try:
                run_date = datetime.fromisoformat(timestamp_str)
                if run_date >= cutoff_date:
                    filtered_runs.append(run)
            except (ValueError, TypeError):
                # Skip runs with invalid timestamps
                continue

    return filtered_runs
