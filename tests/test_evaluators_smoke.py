"""Smoke tests for Phase 2 evaluators."""

from pathlib import Path
from eval.evaluators.data_integrity import DataIntegrityEvaluator
from eval.evaluators.completion_rate import CompletionRateEvaluator


def test_data_integrity_evaluator_smoke(tmp_path: Path):
    """Test DataIntegrityEvaluator with minimal valid JSON outputs."""
    # Create mock output directory with valid JSON files
    (tmp_path / "VERIFY_SUMMARY.json").write_text('{"status":"ok","case_id":"TEST-001"}', encoding="utf-8")
    (tmp_path / "audit_result.json").write_text('{"status":"pass","case_id":"TEST-001"}', encoding="utf-8")
    (tmp_path / "test.manifest.json").write_text(
        '{"sha256":"abc123","bytes":100,"path":"test.txt"}', encoding="utf-8"
    )

    evaluator = DataIntegrityEvaluator()
    result = evaluator(query_id="test_001", output_dir=tmp_path)

    assert result["format_compliance"] is True
    assert result["manifest_integrity"] is True
    assert result["status"] in ("pass", "partial")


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

