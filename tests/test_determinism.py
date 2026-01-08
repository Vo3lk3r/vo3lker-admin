"""
Determinism regression tests for vo3lkr automation.

These tests verify that key workflows produce stable outputs across
multiple runs (except for timestamp fields).

Purpose:
  - Ensure reproducibility of automation outputs
  - Catch non-deterministic behavior regressions
  - Validate hash stability and manifest consistency
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _normalize_json(obj: Any) -> Any:
    """
    Recursively normalize JSON object by removing timestamp fields.

    Removes common timestamp keys:
    - timestamp, created_at, updated_at, generated_at
    - date, datetime, ts
    """
    if isinstance(obj, dict):
        normalized = {}
        for key, value in obj.items():
            # Skip known timestamp fields
            if key.lower() in (
                "timestamp",
                "created_at",
                "updated_at",
                "generated_at",
                "date",
                "datetime",
                "ts",
                "run_timestamp",
                "build_timestamp",
            ):
                continue
            normalized[key] = _normalize_json(value)
        return normalized
    elif isinstance(obj, list):
        return [_normalize_json(item) for item in obj]
    else:
        return obj


def _run_automation_smoke(output_dir: Path, input_file: Path) -> int:
    """
    Run minimal automation workflow via direct function call.

    Returns:
        Exit code from automation run
    """
    from src.automation import run_automation

    # Get project root (test runs from repo root)
    project_root = Path.cwd()

    return run_automation(
        project_root=project_root,
        input_path_str=str(input_file),
        output_dir_str=str(output_dir),
        zip_enabled=False,
    )


def _compare_json_files(file1: Path, file2: Path) -> bool:
    """
    Compare two JSON files after normalizing timestamps.

    Returns:
        True if files match (ignoring timestamps), False otherwise
    """
    if not file1.exists() or not file2.exists():
        return False

    try:
        obj1 = json.loads(file1.read_text(encoding="utf-8"))
        obj2 = json.loads(file2.read_text(encoding="utf-8"))

        norm1 = _normalize_json(obj1)
        norm2 = _normalize_json(obj2)

        return norm1 == norm2
    except Exception:
        return False


def test_automation_determinism_two_runs(tmp_path: Path):
    """
    Test that automation.py produces identical outputs across 2 runs.

    Validates:
    - Report structure consistency
    - Character counts match
    - Exit codes identical
    """
    # Create test input
    input_file = tmp_path / "input.txt"
    input_file.write_text("Test content for determinism check", encoding="utf-8")

    # Run 1
    output_1 = tmp_path / "run1"
    exit_1 = _run_automation_smoke(output_1, input_file)

    # Run 2
    output_2 = tmp_path / "run2"
    exit_2 = _run_automation_smoke(output_2, input_file)

    # Exit codes must match
    assert exit_1 == exit_2, f"Exit codes differ: {exit_1} vs {exit_2}"

    # Both runs should produce reports
    reports_1 = sorted(output_1.glob("report_*.txt"))
    reports_2 = sorted(output_2.glob("report_*.txt"))

    assert len(reports_1) > 0, "Run 1 produced no reports"
    assert len(reports_2) > 0, "Run 2 produced no reports"
    assert len(reports_1) == len(reports_2), f"Report count mismatch: {len(reports_1)} vs {len(reports_2)}"

    # Compare report contents (excluding timestamp in filename)
    for r1, r2 in zip(reports_1, reports_2, strict=False):
        content_1 = r1.read_text(encoding="utf-8")
        content_2 = r2.read_text(encoding="utf-8")

        # Extract character count from reports
        lines_1 = content_1.splitlines()
        lines_2 = content_2.splitlines()

        # Reports should have identical structure
        assert len(lines_1) == len(lines_2), f"Report line count differs: {len(lines_1)} vs {len(lines_2)}"

        # Character count line should be identical
        char_line_1 = [line for line in lines_1 if "Characters:" in line]
        char_line_2 = [line for line in lines_2 if "Characters:" in line]

        assert char_line_1 == char_line_2, "Character counts differ between runs"


def test_hash_cache_determinism(tmp_path: Path):
    """
    Test that hash_cache produces identical SHA256 hashes across runs.

    Validates:
    - Same file -> same hash (always)
    - Hash computation is deterministic
    """
    from src.hash_cache import CachedHasher

    # Create test file
    test_file = tmp_path / "test.txt"
    test_file.write_text("Deterministic content", encoding="utf-8")

    # Create hasher instance
    hasher = CachedHasher()

    # Run 1: compute hash
    hash_1 = hasher.sha256_file(test_file)

    # Run 2: should get same hash (from cache)
    hash_2 = hasher.sha256_file(test_file)

    assert hash_1 == hash_2, f"Hash mismatch: {hash_1} vs {hash_2}"

    # Create new hasher and re-compute (simulates fresh run)
    hasher_2 = CachedHasher()
    hash_3 = hasher_2.sha256_file(test_file)

    assert hash_1 == hash_3, f"Hash changed with new hasher: {hash_1} vs {hash_3}"


def test_evaluator_determinism(tmp_path: Path):
    """
    Test that evaluators produce identical results across runs.

    Validates:
    - Same inputs -> same evaluation results
    - Status/metrics consistent
    """
    from eval.evaluators import CompletionRateEvaluator, DataIntegrityEvaluator

    # Create mock output directory
    output_dir = tmp_path / "output"
    output_dir.mkdir()

    # Minimal valid outputs
    (output_dir / "VERIFY_SUMMARY.json").write_text('{"status":"ok","exit_code":0}', encoding="utf-8")
    (output_dir / "test.manifest.json").write_text(
        '{"sha256":"abc123","bytes":100,"path":"test.txt"}', encoding="utf-8"
    )

    # Run 1
    integrity_eval = DataIntegrityEvaluator()
    completion_eval = CompletionRateEvaluator()

    result_1_integrity = integrity_eval(query_id="test_001", output_dir=output_dir)
    result_1_completion = completion_eval(query_id="verify_001", output_dir=output_dir)

    # Run 2 (same inputs)
    result_2_integrity = integrity_eval(query_id="test_001", output_dir=output_dir)
    result_2_completion = completion_eval(query_id="verify_001", output_dir=output_dir)

    # Normalize and compare (remove timestamps if present)
    norm_1_int = _normalize_json(result_1_integrity)
    norm_2_int = _normalize_json(result_2_integrity)
    assert norm_1_int == norm_2_int, "DataIntegrityEvaluator not deterministic"

    norm_1_comp = _normalize_json(result_1_completion)
    norm_2_comp = _normalize_json(result_2_completion)
    assert norm_1_comp == norm_2_comp, "CompletionRateEvaluator not deterministic"


def test_manifest_determinism(tmp_path: Path):
    """
    Test that manifest generation is deterministic.

    Validates:
    - Same artifacts -> same SHA256 manifest
    - Manifest structure stable
    """
    from src.evidence import write_manifest_for_path

    # Create test artifact
    artifact = tmp_path / "artifact.txt"
    artifact.write_text("Test artifact content", encoding="utf-8")

    # Generate manifest 1
    manifest_dir_1 = tmp_path / "manifests1"
    manifest_dir_1.mkdir()
    write_manifest_for_path(
        target_path=artifact,
        artifacts=[artifact],
        context={"test": "determinism"},
        manifest_dir=manifest_dir_1,
        manifest_stem="test",
    )

    # Generate manifest 2
    manifest_dir_2 = tmp_path / "manifests2"
    manifest_dir_2.mkdir()
    write_manifest_for_path(
        target_path=artifact,
        artifacts=[artifact],
        context={"test": "determinism"},
        manifest_dir=manifest_dir_2,
        manifest_stem="test",
    )

    # Compare manifests (ignoring timestamps)
    manifest_1 = manifest_dir_1 / "test.manifest.json"
    manifest_2 = manifest_dir_2 / "test.manifest.json"

    assert manifest_1.exists() and manifest_2.exists()
    assert _compare_json_files(manifest_1, manifest_2), "Manifests differ between runs"

    # SHA256 files should also match
    sha_1 = manifest_dir_1 / "test.manifest.sha256"
    sha_2 = manifest_dir_2 / "test.manifest.sha256"

    assert sha_1.exists() and sha_2.exists()
    content_1 = sha_1.read_text(encoding="utf-8").strip()
    content_2 = sha_2.read_text(encoding="utf-8").strip()
    assert content_1 == content_2, f"SHA256 hashes differ: {content_1} vs {content_2}"


def test_baseline_runner_determinism(tmp_path: Path, monkeypatch):
    """Baseline runner should produce identical outputs across runs (excluding git sha)."""
    monkeypatch.delenv("AZURE_OPENAI_ENDPOINT", raising=False)
    monkeypatch.delenv("AZURE_OPENAI_API_KEY", raising=False)

    from eval.run_baseline import run as run_baseline

    scenarios_path = tmp_path / "scenarios.jsonl"
    scenarios = [
        {
            "id": "determinism_001",
            "category": "determinism",
            "input": {"command": "echo ok", "prompt": "ok"},
            "expect": {"exit_code": 0},
        },
        {
            "id": "determinism_002",
            "category": "determinism",
            "input": {"command": "echo ok2", "prompt": "ok2"},
            "expect": {"exit_code": 0, "min_score": 0.1},
        },
    ]
    scenarios_path.write_text("\n".join(json.dumps(s) for s in scenarios) + "\n", encoding="utf-8")

    out1 = tmp_path / "out1"
    out2 = tmp_path / "out2"

    payload1 = run_baseline(scenarios_path, out1, threshold=0.5, seed=1337, limit=None)
    payload2 = run_baseline(scenarios_path, out2, threshold=0.5, seed=1337, limit=None)

    def _normalize(payload: dict[str, Any]) -> dict[str, Any]:
        cleaned = json.loads(json.dumps(payload))
        cleaned.pop("git_sha", None)
        return cleaned

    assert _normalize(payload1) == _normalize(payload2), "In-memory payloads differ between runs"

    res1 = json.loads((out1 / "baseline_results.json").read_text(encoding="utf-8"))
    res2 = json.loads((out2 / "baseline_results.json").read_text(encoding="utf-8"))
    res1.pop("git_sha", None)
    res2.pop("git_sha", None)
    assert res1 == res2, "baseline_results.json differs between runs"

    summary1 = (out1 / "baseline_summary.md").read_text(encoding="utf-8")
    summary2 = (out2 / "baseline_summary.md").read_text(encoding="utf-8")
    assert summary1 == summary2, "baseline_summary.md differs between runs"
