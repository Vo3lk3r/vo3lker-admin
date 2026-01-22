from datetime import datetime

from src.performance_metrics import PerformanceMetrics, append_to_history, load_performance_history
from tools.performance_dashboard import generate_performance_dashboard


def test_performance_metrics_evaluator_durations():
    """Test that PerformanceMetrics can store and retrieve evaluator durations."""
    metrics = PerformanceMetrics(
        verify_total_seconds=10.0, evaluator_durations={"step_accuracy": 1.5, "data_integrity": 0.5}
    )

    data = metrics.to_dict()
    assert "evaluator_durations" in data
    assert data["evaluator_durations"]["step_accuracy"] == 1.5

    restored = PerformanceMetrics.from_dict(data)
    assert restored.evaluator_durations == metrics.evaluator_durations


def test_append_to_history_preserves_durations(tmp_path):
    """Test that appending to history preserves evaluator durations."""
    history_path = tmp_path / "history.json"

    metrics = PerformanceMetrics(
        verify_total_seconds=10.0, evaluator_durations={"step_accuracy": 1.2, "semantic_quality": 3.4}
    )

    append_to_history(history_path, metrics)

    history = load_performance_history(history_path)
    assert len(history) == 1
    run = history[0]
    assert "metrics" in run
    assert "evaluator_durations" in run["metrics"]
    assert run["metrics"]["evaluator_durations"]["step_accuracy"] == 1.2


def test_dashboard_generates_stacked_chart(tmp_path):
    """Test that the dashboard generator creates the stacked bar chart data."""
    history = [
        {
            "timestamp": datetime.now().isoformat(),
            "metrics": {
                "verify_total_seconds": 10.0,
                "evaluator_durations": {"step_accuracy": 1.0, "data_integrity": 2.0},
            },
        },
        {
            "timestamp": datetime.now().isoformat(),
            "metrics": {
                "verify_total_seconds": 12.0,
                "evaluator_durations": {"step_accuracy": 1.1, "data_integrity": 2.1},
            },
        },
    ]

    output_path = tmp_path / "dashboard.html"
    generate_performance_dashboard(history, output_path)

    assert output_path.exists()
    html_content = output_path.read_text(encoding="utf-8")

    # Check for stacked bar chart evidence
    assert "Evaluator Duration Breakdown (Stacked)" in html_content
    assert "barmode: 'stack'" in html_content
    assert '"name": "step_accuracy"' in html_content
    assert '"name": "data_integrity"' in html_content
    assert '"type": "bar"' in html_content


def test_dashboard_shows_governance_violations(tmp_path):
    """Test that the dashboard generator creates the governance violations log and chart."""
    history = [
        {
            "timestamp": datetime.now().isoformat(),
            "metrics": {"verify_total_seconds": 10.0},
            "governance_violations": ["P95 Regression: verify_time 10.0 > 8.0"],
        }
    ]

    output_path = tmp_path / "dashboard_gov.html"
    generate_performance_dashboard(history, output_path)

    assert output_path.exists()
    html_content = output_path.read_text(encoding="utf-8")

    # Check for violations log
    assert "Governance Violations Log" in html_content
    # HTML escaped > becomes &gt;
    assert (
        "P95 Regression: verify_time 10.0 &gt; 8.0" in html_content
        or "P95 Regression: verify_time 10.0 > 8.0" in html_content
    )

    # Check for violations chart data
    assert "Governance Violations Timeline (Phase 8.4)" in html_content
