"""
Tests for PerformanceGovernanceEvaluator Shared State Integration.
"""

from pathlib import Path

from eval.evaluators.performance_governance import PerformanceGovernanceEvaluator
from src.shared_state import SharedStateManager


def test_governance_shared_state_compliance_fail(tmp_path: Path):
    """Test governance violation: Compliance Agent Failed."""
    # Setup shared state file
    state_file = tmp_path / "shared_state.json"
    state = SharedStateManager()
    state.set_sync("compliance.status", "failed", agent_name="compliance")
    state.save_to_file(state_file)

    # Initialize evaluator with path to metrics (which is next to shared_state.json)
    # The evaluator looks for shared_state.json in the parent of metrics_path
    metrics_path = tmp_path / "PERFORMANCE_SUMMARY.json"
    metrics_path.touch()

    evaluator = PerformanceGovernanceEvaluator(metrics_path=metrics_path)
    result = evaluator(query_id="test_ss_001")

    assert result["status"] == "partial"
    assert "COMPLIANCE_AGENT_FAILED" in result["violations"]
    assert any("Compliance Agent failed" in r for r in result["recommendations"])


def test_governance_shared_state_autopilot_skips(tmp_path: Path):
    """Test governance recommendation: Autopilot Skipped Files."""
    # Setup shared state file
    state_file = tmp_path / "shared_state.json"
    state = SharedStateManager()
    state.set_sync("compliance.status", "success", agent_name="compliance")
    state.set_sync("autopilot.files_skipped", 5, agent_name="autopilot")
    state.save_to_file(state_file)

    metrics_path = tmp_path / "PERFORMANCE_SUMMARY.json"
    metrics_path.touch()

    evaluator = PerformanceGovernanceEvaluator(metrics_path=metrics_path)
    result = evaluator(query_id="test_ss_002")

    # Should be pass (because skips are just recommendations, not violations in code?)
    # Let's check code:
    # if skipped > 0: recommendations.append(...)
    # It does NOT add to violations list.
    # So status should be "pass" if no other violations.

    assert result["status"] == "pass"
    assert len(result["violations"]) == 0
    assert any("Autopilot skipped 5 files" in r for r in result["recommendations"])


def test_governance_shared_state_missing(tmp_path: Path):
    """Test graceful handling of missing shared state file."""
    metrics_path = tmp_path / "PERFORMANCE_SUMMARY.json"
    metrics_path.touch()

    evaluator = PerformanceGovernanceEvaluator(metrics_path=metrics_path)
    result = evaluator(query_id="test_ss_003")

    assert result["status"] == "pass"
    assert len(result["violations"]) == 0
