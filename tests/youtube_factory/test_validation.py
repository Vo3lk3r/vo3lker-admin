from __future__ import annotations

import json
from pathlib import Path

from youtube_factory.utils.validation import validate_batch_last, validate_master_summary, validate_run_manifest


def test_validate_batch_last_accepts_structured_entry(tmp_path: Path) -> None:
    payload = [
        {
            "index": 1,
            "topic": "topic",
            "exit_code": 0,
            "stdout": "run_id=20260212_125603",
            "run_id": "20260212_125603",
            "dist": "dist/20260212_125603",
            "qa": "PASS",
        }
    ]
    p = tmp_path / "batch_last.json"
    p.write_text(json.dumps(payload), encoding="utf-8")
    assert validate_batch_last(p) == []


def test_validate_run_manifest_flags_missing_checks(tmp_path: Path) -> None:
    payload = {"run_id": "x", "timestamp_utc": "now", "inputs": {}, "outputs": {}, "checks": {}}
    p = tmp_path / "run_manifest.json"
    p.write_text(json.dumps(payload), encoding="utf-8")
    errors = validate_run_manifest(p)
    assert "manifest_missing_checks.qa_passed" in errors
    assert "manifest_missing_checks.qa_metrics" in errors


def test_validate_master_summary_requires_core_keys(tmp_path: Path) -> None:
    p = tmp_path / "summary.json"
    p.write_text(json.dumps({"run_id": "x"}), encoding="utf-8")
    errors = validate_master_summary(p)
    assert any(error.startswith("summary_missing_keys:") for error in errors)
