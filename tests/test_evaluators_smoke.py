"""Smoke tests for Phase 2 evaluators."""

from pathlib import Path

from eval.evaluators.completion_rate import CompletionRateEvaluator
from eval.evaluators.data_integrity import DataIntegrityEvaluator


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
