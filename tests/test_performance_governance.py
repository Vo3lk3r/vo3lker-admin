"""Tests for PerformanceGovernanceEvaluator."""

import json
from pathlib import Path

from eval.evaluators.performance_governance import PerformanceGovernanceEvaluator


def test_governance_pass(tmp_path: Path):
    """Test governance pass with good metrics."""
    system_metrics = {
        "verify_total_seconds": 10.0,
        "hashing_seconds": 1.0,
        "cache_hit_rate": 0.9,
    }

    evaluator = PerformanceGovernanceEvaluator(system_metrics=system_metrics)
    result = evaluator(query_id="test_001")

    assert result["status"] == "pass"
    assert len(result["violations"]) == 0
    assert result["score"] == 1.0


def test_governance_hashing_fail(tmp_path: Path):
    """Test governance violation: Hashing Ratio High."""
    system_metrics = {
        "verify_total_seconds": 10.0,
        "hashing_seconds": 7.0,  # 70%
        "cache_hit_rate": 0.9,
    }

    evaluator = PerformanceGovernanceEvaluator(system_metrics=system_metrics)
    result = evaluator(query_id="test_002")

    assert result["status"] == "partial"
    assert "HASHING_RATIO_HIGH" in result["violations"]
    assert result["score"] == 0.5


def test_governance_cache_fail(tmp_path: Path):
    """Test governance violation: Cache Hit Rate Low."""
    system_metrics = {
        "verify_total_seconds": 10.0,
        "hashing_seconds": 1.0,
        "cache_hit_rate": 0.5,  # 50%
    }

    evaluator = PerformanceGovernanceEvaluator(system_metrics=system_metrics)
    result = evaluator(query_id="test_003")

    assert result["status"] == "partial"
    assert "CACHE_HIT_RATE_LOW" in result["violations"]
    assert result["score"] == 0.5


def test_governance_p95_regression(tmp_path: Path):
    """Test governance violation: P95 Regression."""
    # Setup history file
    history_file = tmp_path / "performance_history.json"
    history_data = {
        "runs": [
            {"metrics": {"verify_total_seconds": 10.0}},
            {"metrics": {"verify_total_seconds": 10.0}},
            {"metrics": {"verify_total_seconds": 10.0}},
        ]
    }
    history_file.write_text(json.dumps(history_data), encoding="utf-8")

    system_metrics = {
        "verify_total_seconds": 20.0,  # 2x regression (threshold is 1.5x)
        "hashing_seconds": 1.0,
        "cache_hit_rate": 0.9,
    }

    evaluator = PerformanceGovernanceEvaluator(history_path=history_file, system_metrics=system_metrics)
    result = evaluator(query_id="test_004")

    assert result["status"] == "partial"
    assert "P95_REGRESSION" in result["violations"]


def test_governance_missing_metrics(tmp_path: Path):
    """Test graceful handling of missing metrics."""
    evaluator = PerformanceGovernanceEvaluator(metrics_path=tmp_path / "missing.json")
    result = evaluator(query_id="test_005")

    # Should pass because no metrics means no violations detected (failsafe)
    # Or should it partial?
    # In current implementation: if metrics is None, violations list is empty -> status pass
    assert result["status"] == "pass"
    assert len(result["violations"]) == 0


def test_governance_strict_mode_blocks_on_violations(tmp_path: Path):
    """Strict mode should fail when governance violations are detected."""
    system_metrics = {
        "verify_total_seconds": 10.0,
        "hashing_seconds": 7.0,  # 70% -> violation
        "cache_hit_rate": 0.9,
    }

    evaluator = PerformanceGovernanceEvaluator(system_metrics=system_metrics, strict_mode=True)
    result = evaluator(query_id="test_006")

    assert result["status"] == "fail"
    assert "HASHING_RATIO_HIGH" in result["violations"]
    assert result["score"] == 0.0
    assert result["severity"] == "critical"


def test_governance_threshold_profile_from_file(tmp_path: Path):
    """Threshold profile should be loaded from JSON file."""
    cfg_file = tmp_path / "thresholds.json"
    cfg_file.write_text(
        json.dumps(
            {
                "profiles": {
                    "tight": {
                        "p95_regression_multiplier": 1.3,
                        "hashing_ratio_max": 0.2,
                        "cache_hit_rate_min": 0.9,
                    }
                }
            }
        ),
        encoding="utf-8",
    )

    system_metrics = {
        "verify_total_seconds": 10.0,
        "hashing_seconds": 3.0,  # 30%
        "cache_hit_rate": 0.89,  # below 90%
    }

    evaluator = PerformanceGovernanceEvaluator(
        system_metrics=system_metrics,
        thresholds_path=cfg_file,
        thresholds_profile="tight",
    )
    result = evaluator(query_id="test_007")

    assert result["status"] == "partial"
    assert "HASHING_RATIO_HIGH" in result["violations"]
    assert "CACHE_HIT_RATE_LOW" in result["violations"]
