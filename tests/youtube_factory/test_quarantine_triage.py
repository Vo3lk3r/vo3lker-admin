from __future__ import annotations

import json
from pathlib import Path

from tools.youtube_quarantine_triage import _build


def test_quarantine_triage_detects_provider_mismatch(tmp_path: Path) -> None:
    qroot = tmp_path / "_quarantine"
    run_dir = qroot / "20260214_000001"
    run_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "run_id": "20260214_000001",
        "inputs": {"style": "tech_authority", "topic_text": "X", "transcript_provider": "whisper"},
        "fallbacks_used": {"transcript_provider_used": "vosk", "captions_mode": "asr_alignment"},
        "checks": {"qa_metrics": {"quality_score": 101.0, "checks": {"caption_pacing_ok": False}}},
    }
    (run_dir / "run_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")

    payload = _build(qroot, window=5)
    assert payload["quarantine_runs"] == 1
    assert payload["runs"][0]["root_cause"] == "provider_mismatch"
    assert payload["runs"][0]["retest_hint"] == "retry_offline_synth_vosk_no_music"
    assert payload["top_root_causes"][0]["cause"] == "provider_mismatch"
