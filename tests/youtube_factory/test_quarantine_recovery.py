from __future__ import annotations

import json
from pathlib import Path

from tools.youtube_quarantine_recovery import (
    _archive_recovered,
    _extract_failed_checks,
    _find_candidates,
    _is_recoverable_failed_checks,
)


def _write_manifest(run_dir: Path, run_id: str, failed_checks: list[str], style: str = "tech_authority") -> None:
    checks = dict.fromkeys(["lufs_ok", "caption_pacing_ok", "hook_ok"], True)
    for chk in failed_checks:
        checks[chk] = False
    payload = {
        "run_id": run_id,
        "inputs": {"topic_text": "Test Topic", "style": style},
        "checks": {"qa_metrics": {"checks": checks}},
    }
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "run_manifest.json").write_text(json.dumps(payload), encoding="utf-8")


def test_extract_failed_checks() -> None:
    manifest = {"checks": {"qa_metrics": {"checks": {"lufs_ok": False, "hook_ok": True, "caption_pacing_ok": False}}}}
    failed = _extract_failed_checks(manifest)
    assert failed == ["caption_pacing_ok", "lufs_ok"]


def test_is_recoverable_failed_checks() -> None:
    assert _is_recoverable_failed_checks(["lufs_ok"]) is True
    assert _is_recoverable_failed_checks(["caption_pacing_ok"]) is True
    assert _is_recoverable_failed_checks(["editing_ok"]) is True
    assert _is_recoverable_failed_checks(["lufs_ok", "caption_pacing_ok"]) is True
    assert _is_recoverable_failed_checks(["hook_ok"]) is False
    assert _is_recoverable_failed_checks([]) is False


def test_find_candidates_filters_non_recoverable(tmp_path: Path) -> None:
    q = tmp_path / "_quarantine"
    _write_manifest(q / "run1", "run1", ["lufs_ok"])
    _write_manifest(q / "run2", "run2", ["hook_ok"])
    candidates = _find_candidates(q, window=10, limit=10)
    assert len(candidates) == 1
    assert candidates[0]["old_run_id"] == "run1"


def test_archive_recovered_moves_folder_and_marks(tmp_path: Path) -> None:
    q = tmp_path / "_quarantine"
    run = q / "run42"
    run.mkdir(parents=True, exist_ok=True)
    (run / "run_manifest.json").write_text("{}", encoding="utf-8")
    _archive_recovered(q, "run42", "new123")
    assert not run.exists()
    resolved = tmp_path / "_quarantine_resolved" / "run42"
    assert resolved.exists()
    marker = json.loads((resolved / "RECOVERED.json").read_text(encoding="utf-8"))
    assert marker["old_run_id"] == "run42"
    assert marker["recovered_run_id"] == "new123"
