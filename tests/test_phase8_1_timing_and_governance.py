from unittest.mock import MagicMock, patch

from eval.evaluators.performance_governance import PerformanceGovernanceEvaluator
from eval.runner import TimingWrapper


def test_timing_wrapper_collects_duration():
    """Test that TimingWrapper measures execution time and updates the dictionary."""
    durations = {}
    # Mock return value can be anything
    mock_result = {"score": 1.0, "details": {}}
    mock_evaluator = MagicMock(return_value=mock_result)

    # Wrap the evaluator
    wrapped = TimingWrapper("test_eval", mock_evaluator, durations)

    # Run it
    with patch("time.perf_counter", side_effect=[0.0, 0.5]):
        result = wrapped()

    assert result == mock_result
    assert "test_eval" in durations
    assert durations["test_eval"] == 0.5

    # Run it again (accumulate)
    with patch("time.perf_counter", side_effect=[1.0, 1.3]):
        wrapped()

    assert durations["test_eval"] == 0.5 + 0.3  # 0.8


def test_governance_evaluator_no_violations():
    """Test governance evaluator with good metrics."""
    evaluator = PerformanceGovernanceEvaluator(history_path=None)

    current_metrics = {"verify_total_seconds": 9.0, "hashing_seconds": 1.0, "cache_hit_rate": 0.95}

    with (
        patch.object(PerformanceGovernanceEvaluator, "_load_current_metrics", return_value=current_metrics),
        patch.object(PerformanceGovernanceEvaluator, "_calculate_historical_avg", return_value=10.0),
    ):
        result = evaluator.evaluate()

        # Result is a dict
        assert result["score"] == 1.0
        assert result["status"] == "pass"
        assert len(result["violations"]) == 0


def test_governance_evaluator_p95_regression():
    """Test governance evaluator detecting P95 regression."""
    evaluator = PerformanceGovernanceEvaluator(history_path=None)

    current_metrics = {
        "verify_total_seconds": 16.0,  # > 10.0 * 1.5 = 15.0
        "hashing_seconds": 1.0,
        "cache_hit_rate": 0.95,
    }

    with (
        patch.object(PerformanceGovernanceEvaluator, "_load_current_metrics", return_value=current_metrics),
        patch.object(PerformanceGovernanceEvaluator, "_calculate_historical_avg", return_value=10.0),
    ):
        result = evaluator.evaluate()

        assert "violations" in result
        violations = result["violations"]
        assert "P95_REGRESSION" in violations


def test_governance_evaluator_hashing_high():
    """Test governance evaluator detecting high hashing ratio."""
    evaluator = PerformanceGovernanceEvaluator(history_path=None)

    current_metrics = {
        "verify_total_seconds": 10.0,
        "hashing_seconds": 7.0,  # 70% > 60%
        "cache_hit_rate": 0.95,
    }

    with (
        patch.object(PerformanceGovernanceEvaluator, "_load_current_metrics", return_value=current_metrics),
        patch.object(PerformanceGovernanceEvaluator, "_calculate_historical_avg", return_value=0.0),
    ):
        result = evaluator.evaluate()

        violations = result["violations"]
        assert "HASHING_RATIO_HIGH" in violations


def test_governance_evaluator_cache_low():
    """Test governance evaluator detecting low cache hit rate."""
    evaluator = PerformanceGovernanceEvaluator(history_path=None)

    current_metrics = {
        "verify_total_seconds": 10.0,
        "hashing_seconds": 1.0,
        "cache_hit_rate": 0.60,  # < 70%
    }

    with (
        patch.object(PerformanceGovernanceEvaluator, "_load_current_metrics", return_value=current_metrics),
        patch.object(PerformanceGovernanceEvaluator, "_calculate_historical_avg", return_value=0.0),
    ):
        result = evaluator.evaluate()

        violations = result["violations"]
        assert "CACHE_HIT_RATE_LOW" in violations
