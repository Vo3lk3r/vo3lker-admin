"""
Helpers for loading and querying performance benchmarks.

Benchmarks are stored in docs/metrics/benchmarks.yml and should be the single
source of truth for latency thresholds.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


def _parse_duration_to_seconds(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, int | float):
        return float(value)
    if isinstance(value, str):
        raw = value.strip().lower()
        try:
            if raw.endswith("ms"):
                return float(raw[:-2].strip()) / 1000.0
            if raw.endswith("s"):
                return float(raw[:-1].strip())
            return float(raw)
        except ValueError:
            return None
    return None


def load_benchmarks(repo_root: Path | None = None) -> list[dict[str, Any]]:
    root = repo_root or Path(__file__).resolve().parent.parent
    path = root / "docs" / "metrics" / "benchmarks.yml"
    if not path.exists():
        return []
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception:
        return []
    if isinstance(data, dict):
        rows = data.get("benchmarks", []) or []
        if not isinstance(rows, list):
            return []
        return [row for row in rows if isinstance(row, dict)]
    return []


def get_latency_p95_threshold_seconds(repo_root: Path | None = None) -> float | None:
    benchmarks = load_benchmarks(repo_root)

    # Preferred explicit metric entry
    for entry in benchmarks:
        if entry.get("metric_name") == "P95_Latency_Threshold":
            value = entry.get("value") or entry.get("threshold")
            parsed = _parse_duration_to_seconds(value)
            if parsed is not None:
                return parsed

    # Fallbacks if metric entry is missing
    for entry in benchmarks:
        if entry.get("workflow_name") in ("Subsystem_MeshSave", "MasterTestSuite_FullRun"):
            value = entry.get("threshold") or entry.get("p95")
            parsed = _parse_duration_to_seconds(value)
            if parsed is not None:
                return parsed

    return None


__all__ = ["get_latency_p95_threshold_seconds", "load_benchmarks"]
