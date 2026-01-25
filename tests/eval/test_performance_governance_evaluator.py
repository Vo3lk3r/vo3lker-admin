"""
Test Phase 8.2: PerformanceGovernanceEvaluator

Validates that:
- Evaluator initializes without errors
- Returns correct output shape (status, score, violations, recommendations)
- Default is warn-only (never blocks)
"""

from __future__ import annotations

import pytest


def test_performance_governance_evaluator_smoke():
    """
    Smoke test: PerformanceGovernanceEvaluator instantiates and evaluates.

    This validates Phase 8.2 basic functionality.
    """
    # Import locally to avoid SDK dependency
    from eval.evaluators.performance_governance import PerformanceGovernanceEvaluator

    evaluator = PerformanceGovernanceEvaluator()

    # Basic attributes
    assert hasattr(evaluator, "name")
    assert evaluator.name == "performance_governance"
    assert hasattr(evaluator, "evaluate")

    # Call evaluate (should succeed)
    result = evaluator.evaluate()

    # Verify output shape
    assert isinstance(result, dict), f"Result should be dict, got {type(result)}"
    assert "status" in result
    assert "score" in result
    assert "violations" in result
    assert "recommendations" in result
    assert "severity" in result

    # Verify types
    assert result["status"] in ["pass", "partial", "fail"]
    assert isinstance(result["score"], int | float)
    assert 0.0 <= result["score"] <= 1.0
    assert isinstance(result["violations"], list)
    assert isinstance(result["recommendations"], list)


def test_performance_governance_evaluator_warn_only():
    """
    Validate Phase 8.2 core design: warn-only, never blocks.

    Governance evaluator should never cause a test failure.
    """
    from eval.evaluators.performance_governance import PerformanceGovernanceEvaluator

    evaluator = PerformanceGovernanceEvaluator()
    result = evaluator.evaluate()

    # Phase 8.2 is baseline (no actual violation detection yet)
    # Expected: status="pass" with no violations
    assert result["status"] in ["pass", "partial"], "Phase 8.2 should never return 'fail'"
    assert result["severity"] in ["info", "warning"]


def test_performance_governance_evaluator_detection_methods():
    """
    Validate internal detection methods (for future Phase 8.3).

    These methods are currently unused but will be active in Phase 8.3
    when we have access to historical metrics.
    """
    from eval.evaluators.performance_governance import PerformanceGovernanceEvaluator

    evaluator = PerformanceGovernanceEvaluator()

    # Test P95 detection (> is strict, not >=)
    assert evaluator._detect_p95_regression(15.0, 10.0) is False  # 15.0 == 10*1.5, not >
    assert evaluator._detect_p95_regression(15.1, 10.0) is True  # 15.1 > 10*1.5=15.0
    assert evaluator._detect_p95_regression(14.0, 10.0) is False  # 14.0 < 10*1.5

    # Test hashing high (> 0.05 per AGENTS.md)
    assert evaluator._detect_hashing_high(0.5, 10.0) is False  # 0.5/10=0.05, == 0.05 not >
    assert evaluator._detect_hashing_high(0.6, 10.0) is True  # 0.6/10=0.06 > 0.05
    assert evaluator._detect_hashing_high(0.4, 10.0) is False  # 0.4/10=0.04 < 0.05

    # Test cache low (< 0.80 per AGENTS.md)
    assert evaluator._detect_cache_low(0.79) is True  # 0.79 < 0.80
    assert evaluator._detect_cache_low(0.80) is False  # 0.80 == 0.80
    assert evaluator._detect_cache_low(0.81) is False  # 0.81 > 0.80


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
