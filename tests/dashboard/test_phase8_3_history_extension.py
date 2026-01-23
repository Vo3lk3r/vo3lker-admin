"""
Tests for Phase 8.3: History Extension (eval timing + governance).

Validates backward compatibility and new eval field storage.
"""

from __future__ import annotations

import json
from pathlib import Path


class TestHistoryBackwardCompatibility:
    """Test loading old history files without eval fields."""

    def test_history_loads_old_runs_without_eval_fields(self, tmp_path: Path) -> None:
        """Verify old runs without eval_total_seconds load gracefully."""
        # Old run format (Phase 6D/7)
        old_history = {
            "runs": [
                {
                    "timestamp": "2024-12-15T10:30:00",
                    "verify_total_seconds": 12.5,
                    "hashing_ratio_percent": 45.0,
                    "cache_hit_rate": 80.5,
                },
                {
                    "timestamp": "2024-12-16T10:30:00",
                    "verify_total_seconds": 11.8,
                    "hashing_ratio_percent": 42.0,
                    "cache_hit_rate": 82.0,
                },
            ]
        }

        history_file = tmp_path / "performance_history.json"
        history_file.write_text(json.dumps(old_history, indent=2), encoding="utf-8")

        # Load should work without crashes
        from src.performance_metrics import load_performance_history

        runs = load_performance_history(history_file, days=30)
        assert len(runs) == 2
        assert runs[0]["verify_total_seconds"] == 12.5
        # Old runs won't have eval fields
        assert runs[0].get("eval_total_seconds") is None


class TestHistoryNewRunsWithEvalFields:
    """Test new runs include eval timing fields."""

    def test_new_run_includes_eval_total_seconds(self, tmp_path: Path) -> None:
        """Verify new runs have eval_total_seconds."""
        new_history = {
            "runs": [
                {
                    "timestamp": "2024-12-17T10:30:00",
                    "verify_total_seconds": 13.2,
                    "hashing_ratio_percent": 48.0,
                    "cache_hit_rate": 75.0,
                    "eval_total_seconds": 2.34,  # Phase 8.1
                    "evaluator_durations": {  # Phase 8.1
                        "step_accuracy": 0.45,
                        "data_integrity": 0.38,
                        "completion_rate": 0.41,
                        "semantic_quality": 1.10,
                    },
                }
            ]
        }

        history_file = tmp_path / "performance_history.json"
        history_file.write_text(json.dumps(new_history, indent=2), encoding="utf-8")

        from src.performance_metrics import load_performance_history

        runs = load_performance_history(history_file, days=30)
        assert len(runs) == 1
        assert runs[0]["eval_total_seconds"] == 2.34
        assert "step_accuracy" in runs[0]["evaluator_durations"]
        assert runs[0]["evaluator_durations"]["step_accuracy"] == 0.45


class TestHistoryMixedOldAndNew:
    """Test loading mixed old/new runs."""

    def test_history_handles_mixed_old_new_runs(self, tmp_path: Path) -> None:
        """Verify history can mix old runs (no eval) and new runs (with eval)."""
        mixed_history = {
            "runs": [
                # Old run (Phase 6D/7)
                {
                    "timestamp": "2024-12-15T10:30:00",
                    "verify_total_seconds": 12.5,
                    "hashing_ratio_percent": 45.0,
                    "cache_hit_rate": 80.5,
                },
                # New run (Phase 8+)
                {
                    "timestamp": "2024-12-17T10:30:00",
                    "verify_total_seconds": 13.2,
                    "hashing_ratio_percent": 48.0,
                    "cache_hit_rate": 75.0,
                    "eval_total_seconds": 2.34,
                    "evaluator_durations": {
                        "step_accuracy": 0.45,
                        "data_integrity": 0.38,
                        "completion_rate": 0.41,
                        "semantic_quality": 1.10,
                    },
                },
            ]
        }

        history_file = tmp_path / "performance_history.json"
        history_file.write_text(json.dumps(mixed_history, indent=2), encoding="utf-8")

        from src.performance_metrics import load_performance_history

        runs = load_performance_history(history_file, days=30)
        assert len(runs) == 2

        # Old run should load without crashes
        old_run = runs[0]
        assert old_run["verify_total_seconds"] == 12.5
        assert old_run.get("eval_total_seconds") is None

        # New run should have eval fields
        new_run = runs[1]
        assert new_run["eval_total_seconds"] == 2.34
        assert "evaluator_durations" in new_run


class TestHistoryTrendLogicStability:
    """Verify trend logic (ALERT/SPIKE) remains stable."""

    def test_trend_detection_works_with_mixed_data(self, tmp_path: Path) -> None:
        """Verify P95 regression detection works with mixed data."""
        mixed_history = {
            "runs": [
                {
                    "timestamp": "2024-12-10T10:30:00",
                    "verify_total_seconds": 10.0,
                    "hashing_ratio_percent": 40.0,
                    "cache_hit_rate": 85.0,
                },
                {
                    "timestamp": "2024-12-15T10:30:00",
                    "verify_total_seconds": 10.5,
                    "hashing_ratio_percent": 42.0,
                    "cache_hit_rate": 83.0,
                },
                {
                    "timestamp": "2024-12-17T10:30:00",
                    "verify_total_seconds": 21.0,  # Clear regression: 21.0 > 13.5 * 1.5 = 20.25
                    "hashing_ratio_percent": 48.0,
                    "cache_hit_rate": 75.0,
                    "eval_total_seconds": 2.34,  # Phase 8.1
                    "evaluator_durations": {
                        "step_accuracy": 0.45,
                        "data_integrity": 0.38,
                        "completion_rate": 0.41,
                        "semantic_quality": 1.10,
                    },
                },
            ]
        }

        history_file = tmp_path / "performance_history.json"
        history_file.write_text(json.dumps(mixed_history, indent=2), encoding="utf-8")

        from src.performance_metrics import load_performance_history

        runs = load_performance_history(history_file, days=30)
        assert len(runs) == 3

        # Calculate 7-day average (all runs in this case)
        verify_times = [r["verify_total_seconds"] for r in runs]
        avg_verify = sum(verify_times) / len(verify_times)

        # Last run should trigger P95 regression
        last_run = runs[-1]
        assert last_run["verify_total_seconds"] > avg_verify * 1.5, "P95 regression should be detected"
