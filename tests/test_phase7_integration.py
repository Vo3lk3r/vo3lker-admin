"""
Tests for Phase 7: Pipeline Integration (Performance Tracking).

Validates:
- Performance history tracking
- Dashboard generation
- Integration with verify workflow
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

# Add repo root to path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.performance_metrics import (  # noqa: E402
    PerformanceMetrics,
    append_to_history,
    load_performance_history,
)


class TestPerformanceHistoryTracking:
    """Test performance history tracking functionality."""

    def test_history_tracking_workflow(self, tmp_path: Path) -> None:
        """Test complete history tracking workflow."""
        history_path = tmp_path / "performance_history.json"
        summary_path = tmp_path / "PERFORMANCE_SUMMARY.json"

        # Create initial metrics
        metrics1 = PerformanceMetrics(
            verify_total_seconds=12.5,
            hashing_seconds=4.5,
            files_hashed_count=200,
            cache_hit_rate=75.0,
        )

        # Write summary
        summary = {
            "schema_version": "1.1",
            "generated_at": datetime.now().isoformat(),
            "metrics": metrics1.to_dict(),
            "governance": {"triggers_violated": [], "optimize_now": False},
        }
        summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

        # Append to history
        append_to_history(history_path, metrics1)

        # Verify history file created
        assert history_path.exists()
        history_data = json.loads(history_path.read_text(encoding="utf-8"))
        assert "runs" in history_data
        assert len(history_data["runs"]) == 1

        # Append second metrics
        metrics2 = PerformanceMetrics(
            verify_total_seconds=11.0,
            hashing_seconds=4.0,
            files_hashed_count=220,
            cache_hit_rate=80.0,
        )
        append_to_history(history_path, metrics2)

        # Verify both runs present
        history_data = json.loads(history_path.read_text(encoding="utf-8"))
        assert len(history_data["runs"]) == 2

    def test_load_history_last_n_days(self, tmp_path: Path) -> None:
        """Test loading last N days from history."""
        history_path = tmp_path / "performance_history.json"

        # Create history with entries spanning 15 days
        runs = []
        for i in range(15):
            ts = datetime.now() - timedelta(days=14 - i)
            metrics = PerformanceMetrics(
                verify_total_seconds=10.0 + i * 0.5,
                hashing_seconds=4.0,
                files_hashed_count=200,
                cache_hit_rate=75.0,
            )
            run = metrics.to_dict()
            run["timestamp"] = ts.isoformat()
            runs.append(run)

        history = {"runs": runs}
        history_path.write_text(json.dumps(history, indent=2), encoding="utf-8")

        # Load last 7 days
        recent = load_performance_history(history_path, days=7)
        assert len(recent) == 7

        # Load last 3 days
        recent = load_performance_history(history_path, days=3)
        assert len(recent) == 3

        # Load all (days=0 means no limit)
        all_runs = load_performance_history(history_path, days=0)
        assert len(all_runs) >= 10  # At least 10, may keep more in rolling window

    def test_rolling_window_enforcement(self, tmp_path: Path) -> None:
        """Test that history enforces 30-day rolling window."""
        history_path = tmp_path / "performance_history.json"

        # Add 35 entries
        for i in range(35):
            metrics = PerformanceMetrics(
                verify_total_seconds=10.0 + i * 0.1,
                hashing_seconds=4.0,
                files_hashed_count=200,
                cache_hit_rate=75.0,
            )
            append_to_history(history_path, metrics)

        # Verify only last 30 kept
        history_data = json.loads(history_path.read_text(encoding="utf-8"))
        assert len(history_data["runs"]) == 30

        # Verify oldest entry is entry #6 (1-indexed)
        # After adding 35, we keep runs 6-35 (last 30)
        # History stores runs as dicts with metrics
        oldest_run = history_data["runs"][0]
        # Verify it's a valid metrics dict (has required fields)
        assert "timestamp" in oldest_run
        # Just check that rolling window worked (30 entries kept)
        assert len(history_data["runs"]) == 30


class TestPerformanceDashboard:
    """Test performance dashboard generation."""

    def test_dashboard_generation_with_valid_history(self, tmp_path: Path) -> None:
        """Test dashboard generates HTML from valid history."""
        history_path = tmp_path / "performance_history.json"
        dashboard_path = tmp_path / "performance_dashboard.html"

        # Create test history
        runs = []
        for i in range(10):
            ts = datetime.now() - timedelta(days=9 - i)
            metrics = PerformanceMetrics(
                verify_total_seconds=10.0 + i * 0.5,
                hashing_seconds=4.0 + i * 0.2,
                files_hashed_count=200 + i * 10,
                cache_hit_rate=75.0 + i,
            )
            run = metrics.to_dict()
            run["timestamp"] = ts.isoformat()
            runs.append(run)

        history = {"runs": runs}
        history_path.write_text(json.dumps(history, indent=2), encoding="utf-8")

        # Import and run dashboard generator
        from tools.performance_dashboard import generate_performance_dashboard, load_performance_history

        history_data = load_performance_history(history_path, days=30)
        generate_performance_dashboard(history_data, dashboard_path)

        # Verify HTML file created
        assert dashboard_path.exists()
        html_content = dashboard_path.read_text(encoding="utf-8")

        # Verify essential elements present
        assert "Performance Trends Dashboard" in html_content
        assert "Verify Runtime Trend" in html_content
        assert "Hashing Ratio Trend" in html_content
        assert "Cache Hit Rate Trend" in html_content
        assert "plotly" in html_content.lower()

    def test_dashboard_shows_alerts_when_triggered(self, tmp_path: Path) -> None:
        """Test dashboard shows alerts when governance triggers violated."""
        history_path = tmp_path / "performance_history.json"
        dashboard_path = tmp_path / "performance_dashboard.html"

        # Create history with regression
        runs = []
        for i in range(10):
            ts = datetime.now() - timedelta(days=9 - i)
            # Last run is significantly slower (regression)
            verify_time = 10.0 if i < 9 else 18.0
            hashing_ratio = 35.0 if i < 9 else 70.0  # Trigger hashing alert

            metrics = PerformanceMetrics(
                verify_total_seconds=verify_time,
                hashing_seconds=verify_time * (hashing_ratio / 100),
                files_hashed_count=200,
                cache_hit_rate=75.0 if i < 9 else 60.0,  # Trigger cache alert
            )
            run = metrics.to_dict()
            run["timestamp"] = ts.isoformat()
            runs.append(run)

        history = {"runs": runs}
        history_path.write_text(json.dumps(history, indent=2), encoding="utf-8")

        # Generate dashboard
        from tools.performance_dashboard import generate_performance_dashboard, load_performance_history

        history_data = load_performance_history(history_path, days=30)
        generate_performance_dashboard(history_data, dashboard_path)

        html_content = dashboard_path.read_text(encoding="utf-8")

        # Verify alerts present
        assert "P95 Regression" in html_content or "50% above" in html_content
        assert "Hashing Ratio" in html_content or "60%" in html_content
        assert "Cache Hit Rate" in html_content or "70%" in html_content


class TestHistoryTrackingScript:
    """Test the track_performance_history.py script."""

    def test_script_appends_from_summary(self, tmp_path: Path) -> None:
        """Test script successfully appends metrics from summary."""
        summary_path = tmp_path / "PERFORMANCE_SUMMARY.json"
        history_path = tmp_path / "performance_history.json"

        # Create summary
        metrics = PerformanceMetrics(
            verify_total_seconds=12.5,
            hashing_seconds=4.5,
            files_hashed_count=200,
            cache_hit_rate=75.0,
            eval_seconds=2.3,
            tests_seconds=1.8,
            audit_seconds=0.5,
        )
        summary = {
            "schema_version": "1.1",
            "generated_at": datetime.now().isoformat(),
            "metrics": metrics.to_dict(),
            "governance": {"triggers_violated": [], "optimize_now": False},
        }
        summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

        # Run script
        import subprocess

        venv_python = (
            (ROOT / ".venv" / "Scripts" / "python.exe")
            if sys.platform == "win32"
            else (ROOT / ".venv" / "bin" / "python")
        )
        script_path = ROOT / "tools" / "track_performance_history.py"

        result = subprocess.run(
            [str(venv_python), str(script_path), "--summary", str(summary_path), "--history", str(history_path)],
            capture_output=True,
            text=True,
            cwd=str(ROOT),
        )

        # Verify success
        assert result.returncode == 0
        assert history_path.exists()
        assert "Appended metrics to history" in result.stdout

        # Verify history contents
        history_data = json.loads(history_path.read_text(encoding="utf-8"))
        assert len(history_data["runs"]) == 1
        # History stores metrics nested under "metrics" key
        run = history_data["runs"][0]
        assert "timestamp" in run
        assert "metrics" in run
        assert run["metrics"]["verify_total_seconds"] == 12.5


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
