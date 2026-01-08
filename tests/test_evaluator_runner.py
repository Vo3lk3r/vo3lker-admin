"""Tests for evaluator runner CLI."""

from pathlib import Path
import json
import subprocess
import sys


def test_run_evaluators_cli_smoke(tmp_path: Path):
    """Test evaluator runner CLI with minimal valid outputs."""
    # Create mock output directory
    output_dir = tmp_path / "output"
    output_dir.mkdir()

    # Create minimal valid outputs
    (output_dir / "VERIFY_SUMMARY.json").write_text(
        '{"status":"ok","exit_code":0}', encoding="utf-8"
    )
    (output_dir / "quality_gate_result.json").write_text(
        '{"pass":true}', encoding="utf-8"
    )
    (output_dir / "test.manifest.json").write_text(
        '{"sha256":"abc123","bytes":100,"path":"test.txt"}', encoding="utf-8"
    )

    # Run evaluator CLI
    eval_out = tmp_path / "eval_results"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "eval.run_evaluators",
            "--query",
            "verify_smoke_001",
            "--output",
            str(output_dir),
            "--out-dir",
            str(eval_out),
        ],
        capture_output=True,
        text=True,
    )

    # Verify CLI executed (may exit with 10 if evaluators partially fail)
    assert result.returncode in (0, 10), f"Unexpected exit code: {result.returncode}\nStderr: {result.stderr}"

    # Verify results file created
    result_file = eval_out / "eval_result_verify_smoke_001.json"
    assert result_file.exists(), "Evaluation result file not created"

    # Verify results structure
    results = json.loads(result_file.read_text())
    assert "query_id" in results
    assert results["query_id"] == "verify_smoke_001"
    assert "evaluators" in results
    assert "data_integrity" in results["evaluators"]
    assert "completion_rate" in results["evaluators"]
    assert "overall_status" in results
    assert results["overall_status"] in ("pass", "partial", "fail")


def test_run_evaluators_full_mode(tmp_path: Path):
    """Test evaluator runner with --full flag (includes all evaluators)."""
    output_dir = tmp_path / "output"
    output_dir.mkdir()

    # Minimal output
    (output_dir / "VERIFY_SUMMARY.json").write_text('{"status":"ok"}', encoding="utf-8")

    eval_out = tmp_path / "eval_results"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "eval.run_evaluators",
            "--query",
            "verify_full_001",
            "--output",
            str(output_dir),
            "--out-dir",
            str(eval_out),
            "--full",
        ],
        capture_output=True,
        text=True,
    )

    # Should run without crash (exit code 0 or 10)
    assert result.returncode in (0, 10), f"CLI crashed: {result.stderr}"

    # Verify extended evaluators ran
    result_file = eval_out / "eval_result_verify_full_001.json"
    assert result_file.exists()

    results = json.loads(result_file.read_text())
    evaluators = results.get("evaluators", {})

    # Core evaluators
    assert "data_integrity" in evaluators
    assert "completion_rate" in evaluators

    # Extended evaluators (with --full)
    assert "step_accuracy" in evaluators
    assert "semantic_quality" in evaluators
