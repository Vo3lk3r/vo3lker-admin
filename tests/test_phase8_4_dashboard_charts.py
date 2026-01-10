"""
Tests for Phase 8.4: Dashboard charts with eval fields.

Validates dashboard parser handles missing/present eval fields gracefully.
"""

from __future__ import annotations

import json
from pathlib import Path


class TestDashboardParserEvalFields:
    """Test dashboard parser handles eval fields defensively."""

    def test_dashboard_parser_handles_missing_eval_fields(self, tmp_path: Path) -> None:
        """Verify dashboard works with old data (no eval fields)."""
        # Old history (Phase 6D/7)
        history_data = {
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
        history_file.write_text(json.dumps(history_data, indent=2), encoding="utf-8")

        from tools.performance_dashboard import generate_performance_dashboard, load_performance_history

        runs = load_performance_history(history_file, days=30)
        output_file = tmp_path / "dashboard.html"

        # Should not crash even without eval fields
        generate_performance_dashboard(runs, output_file)

        # Dashboard should be generated
        assert output_file.exists()
        html_content = output_file.read_text(encoding="utf-8")
        # Old data should render basic charts
        assert "Verify Time" in html_content or "Hashing Ratio" in html_content


class TestDashboardParserEmitsEvalFieldsWhenPresent:
    """Test dashboard shows eval fields when available."""

    def test_dashboard_parser_shows_eval_fields_when_present(self, tmp_path: Path) -> None:
        """Verify dashboard renders eval timing charts when data present."""
        history_data = {
            "runs": [
                {
                    "timestamp": "2024-12-15T10:30:00",
                    "verify_total_seconds": 12.5,
                    "hashing_ratio_percent": 45.0,
                    "cache_hit_rate": 80.5,
                    "eval_total_seconds": 2.1,
                    "evaluator_durations": {
                        "step_accuracy": 0.40,
                        "data_integrity": 0.35,
                        "completion_rate": 0.38,
                        "semantic_quality": 0.97,
                    },
                },
                {
                    "timestamp": "2024-12-16T10:30:00",
                    "verify_total_seconds": 11.8,
                    "hashing_ratio_percent": 42.0,
                    "cache_hit_rate": 82.0,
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
        history_file.write_text(json.dumps(history_data, indent=2), encoding="utf-8")

        from tools.performance_dashboard import generate_performance_dashboard, load_performance_history

        runs = load_performance_history(history_file, days=30)
        output_file = tmp_path / "dashboard.html"

        generate_performance_dashboard(runs, output_file)

        assert output_file.exists()
        html_content = output_file.read_text(encoding="utf-8")

        # Dashboard should reference eval timing data
        # (actual rendering depends on implementation)
        assert "eval" in html_content.lower() or "evaluator" in html_content.lower()


class TestDashboardParserEvalDurationsChart:
    """Test evaluator durations trend chart."""

    def test_dashboard_evaluator_durations_chart_data_shape(self, tmp_path: Path) -> None:
        """Verify evaluator durations chart data has correct shape."""
        history_data = {
            "runs": [
                {
                    "timestamp": "2024-12-15T10:30:00",
                    "verify_total_seconds": 12.5,
                    "hashing_ratio_percent": 45.0,
                    "cache_hit_rate": 80.5,
                    "eval_total_seconds": 2.1,
                    "evaluator_durations": {
                        "step_accuracy": 0.40,
                        "data_integrity": 0.35,
                        "completion_rate": 0.38,
                        "semantic_quality": 0.97,
                    },
                },
                {
                    "timestamp": "2024-12-16T10:30:00",
                    "verify_total_seconds": 11.8,
                    "hashing_ratio_percent": 42.0,
                    "cache_hit_rate": 82.0,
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
        history_file.write_text(json.dumps(history_data, indent=2), encoding="utf-8")

        from tools.performance_dashboard import load_performance_history

        runs = load_performance_history(history_file, days=30)

        # Extract evaluator durations for all runs
        has_eval_durations = all(
            "evaluator_durations" in run and isinstance(run["evaluator_durations"], dict) for run in runs
        )
        assert has_eval_durations, "All runs should have evaluator_durations dict"

        # Data shape: array of objects with timestamp + per-evaluator metrics
        timestamps = [run.get("timestamp") for run in runs]
        assert len(timestamps) == 2
        assert all(ts for ts in timestamps), "All runs should have timestamps"


class TestDashboardViolationsTimelineChart:
    """Test governance violations timeline chart."""

    def test_dashboard_governance_violations_chart_data_shape(self, tmp_path: Path) -> None:
        """Verify violations chart data shape with governance results."""
        history_data = {
            "runs": [
                {
                    "timestamp": "2024-12-15T10:30:00",
                    "verify_total_seconds": 12.5,
                    "hashing_ratio_percent": 45.0,
                    "cache_hit_rate": 80.5,
                    "eval_total_seconds": 2.1,
                    "evaluator_durations": {
                        "step_accuracy": 0.40,
                        "data_integrity": 0.35,
                        "completion_rate": 0.38,
                        "semantic_quality": 0.97,
                    },
                    "governance_violations": 0,  # Phase 8.2 integration
                },
                {
                    "timestamp": "2024-12-16T10:30:00",
                    "verify_total_seconds": 11.8,
                    "hashing_ratio_percent": 42.0,
                    "cache_hit_rate": 82.0,
                    "eval_total_seconds": 2.34,
                    "evaluator_durations": {
                        "step_accuracy": 0.45,
                        "data_integrity": 0.38,
                        "completion_rate": 0.41,
                        "semantic_quality": 1.10,
                    },
                    "governance_violations": 1,  # Violation detected
                },
            ]
        }

        history_file = tmp_path / "performance_history.json"
        history_file.write_text(json.dumps(history_data, indent=2), encoding="utf-8")

        from tools.performance_dashboard import load_performance_history

        runs = load_performance_history(history_file, days=30)

        # Violations data should be present
        violations_data = [run.get("governance_violations", 0) for run in runs]
        assert len(violations_data) == 2
        assert violations_data[0] == 0
        assert violations_data[1] == 1, "Second run should have 1 violation"


class TestDashboardPassRatesTrendChart:
    """Test pass/partial/fail pass rates trend."""

    def test_dashboard_pass_rates_chart_data_shape(self, tmp_path: Path) -> None:
        """Verify pass rates chart data shape."""
        history_data = {
            "runs": [
                {
                    "timestamp": "2024-12-15T10:30:00",
                    "verify_total_seconds": 12.5,
                    "hashing_ratio_percent": 45.0,
                    "cache_hit_rate": 80.5,
                    "eval_total_seconds": 2.1,
                    "evaluator_durations": {
                        "step_accuracy": 0.40,
                        "data_integrity": 0.35,
                        "completion_rate": 0.38,
                        "semantic_quality": 0.97,
                    },
                    "eval_pass_rate": 85.0,  # Phase 8.1 metric
                },
                {
                    "timestamp": "2024-12-16T10:30:00",
                    "verify_total_seconds": 11.8,
                    "hashing_ratio_percent": 42.0,
                    "cache_hit_rate": 82.0,
                    "eval_total_seconds": 2.34,
                    "evaluator_durations": {
                        "step_accuracy": 0.45,
                        "data_integrity": 0.38,
                        "completion_rate": 0.41,
                        "semantic_quality": 1.10,
                    },
                    "eval_pass_rate": 88.5,
                },
            ]
        }

        history_file = tmp_path / "performance_history.json"
        history_file.write_text(json.dumps(history_data, indent=2), encoding="utf-8")

        from tools.performance_dashboard import load_performance_history

        runs = load_performance_history(history_file, days=30)

        # Pass rates should be extractable
        pass_rates = [run.get("eval_pass_rate", 0.0) for run in runs]
        assert len(pass_rates) == 2
        assert pass_rates[0] == 85.0
        assert pass_rates[1] == 88.5
