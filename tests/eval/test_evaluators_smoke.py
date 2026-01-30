"""Smoke tests for Phase 2 evaluators."""

from pathlib import Path

from eval.evaluators.completion_rate import CompletionRateEvaluator
from eval.evaluators.data_integrity import DataIntegrityEvaluator
from eval.evaluators.semantic_quality import SemanticQualityEvaluator


def test_data_integrity_evaluator_smoke(tmp_path: Path):
    """Test DataIntegrityEvaluator with minimal valid JSON outputs."""
    # Create mock output directory with valid JSON files
    (tmp_path / "VERIFY_SUMMARY.json").write_text('{"status":"ok","case_id":"TEST-001"}', encoding="utf-8")
    (tmp_path / "audit_result.json").write_text('{"status":"pass","case_id":"TEST-001"}', encoding="utf-8")
    (tmp_path / "test.manifest.json").write_text('{"sha256":"abc123","bytes":100,"path":"test.txt"}', encoding="utf-8")

    evaluator = DataIntegrityEvaluator()
    # PATCH A: Pass case_dir and artifact_paths to avoid "NO_ARTIFACTS" skip
    result = evaluator(
        query_id="test_001",
        output_dir=tmp_path,
        case_dir=tmp_path,  # Provide case_dir to trigger artifact validation
        artifact_paths=["test.txt"],
    )

    # Should pass (not skipped) since artifacts are provided
    assert result["status"] in ("pass", "partial", "fail")
    assert result["counted"] is True


def test_data_integrity_evaluator_no_artifacts(tmp_path: Path):
    """Test DataIntegrityEvaluator skips when no artifacts provided (PATCH A)."""
    evaluator = DataIntegrityEvaluator()
    # Call without case_dir and artifact_paths
    result = evaluator(query_id="test_002", output_dir=tmp_path)

    # Should be skipped when no artifacts
    assert result["status"] == "skipped"
    assert result["counted"] is False
    assert "NO_ARTIFACTS" in result.get("reason_codes", [])


def test_completion_rate_evaluator_smoke(tmp_path: Path):
    """Test CompletionRateEvaluator with expected verify outputs."""
    # Create mock verify outputs
    (tmp_path / "VERIFY_SUMMARY.json").write_text('{"status":"ok"}', encoding="utf-8")
    (tmp_path / "quality_gate_result.json").write_text('{"pass":true}', encoding="utf-8")
    (tmp_path / "audit_result.json").write_text('{"pass":true}', encoding="utf-8")

    evaluator = CompletionRateEvaluator()
    result = evaluator(query_id="verify_001", output_dir=tmp_path)

    assert result["completion_rate"] > 0.0
    assert result["status"] in ("pass", "partial", "fail")
    assert "present_outputs" in result


def test_semantic_quality_evaluator_smoke():
    """Test SemanticQualityEvaluator with fallback heuristic."""
    evaluator = SemanticQualityEvaluator()
    evaluator.cache = None  # Disable cache to test new logic

    # Test success case (should be pass)
    result_success = evaluator(
        query_id="verify_001",
        exit_code=0,
        status="success",
        output_sample="All steps completed successfully. VERIFY_SUMMARY generated.",
    )
    assert result_success["status"] == "pass"
    assert result_success["score"] >= 0.70

    # Test failure case with clear message (should be pass due to error category recognition)
    result_fail = evaluator(
        query_id="verify_002",
        exit_code=1,
        status="failed",
        output_sample="Connection timeout: Could not reach the API server.",
    )
    # With exit_code 1, fallback completeness=0.6, clarity=0.7 -> score=0.65
    # Plus error category adjustment (+0.15) -> 0.80 (pass)
    assert result_fail["status"] == "pass"
    assert result_fail["score"] >= 0.75

    # Test ambiguous failure case (should be partial)
    result_ambiguous = evaluator(query_id="verify_003", exit_code=1, status="failed", output_sample="Error occurred.")
    # completeness=0.6, clarity=0.7 (length > 5) -> score=0.65
    # No category adjustment -> 0.65 (partial)
    assert result_ambiguous["status"] == "partial"
