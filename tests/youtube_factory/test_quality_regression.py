from __future__ import annotations

import json
from pathlib import Path

from tools.youtube_quality_regression import collect_manifests, summarize


def _write_manifest(path: Path, run_id: str, quality: int, passed: bool) -> None:
    payload = {
        "run_id": run_id,
        "checks": {
            "qa_passed": passed,
            "qa_metrics": {
                "quality_score": quality,
                "audio": {"estimated_lufs": -14.0},
                "checks": {"hook_ok": passed},
            },
        },
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def test_collect_manifests_includes_quarantine(tmp_path: Path) -> None:
    _write_manifest(tmp_path / "2026" / "run_manifest.json", "2026", 90, True)
    _write_manifest(tmp_path / "_quarantine" / "2025" / "run_manifest.json", "2025", 70, False)
    manifests = collect_manifests(tmp_path, window=10)
    ids = {m["run_id"] for m in manifests}
    assert "2026" in ids
    assert "2025" in ids


def test_summarize_exposes_last_run_ids(tmp_path: Path) -> None:
    _write_manifest(tmp_path / "a" / "run_manifest.json", "a", 90, True)
    _write_manifest(tmp_path / "b" / "run_manifest.json", "b", 80, False)
    manifests = collect_manifests(tmp_path, window=10)
    summary = summarize(manifests)
    assert "last_run_ids" in summary
    assert isinstance(summary["last_run_ids"], list)
