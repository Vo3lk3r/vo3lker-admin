from __future__ import annotations

import json
from pathlib import Path

from tools.youtube_publish_readiness import _check_run


def _seed_run(
    run_dir: Path,
    *,
    link_mode: str,
    link_url: str,
    final_cut_approved: bool = True,
    transcript_requested: str = "auto",
    transcript_used: str = "whisper",
    captions_mode: str = "asr_alignment",
) -> None:
    upload_kit = run_dir / "upload_kit"
    upload_kit.mkdir(parents=True, exist_ok=True)
    (upload_kit / "links.txt").write_text(link_url, encoding="utf-8")
    (upload_kit / "chapters.txt").write_text("00:00 Hook", encoding="utf-8")
    (run_dir / "QA_REPORT.md").write_text("Status: **PASS**", encoding="utf-8")
    (run_dir / "FINAL_CUT_APPROVAL.json").write_text(
        json.dumps(
            {
                "approved": final_cut_approved,
                "reviewer": "jan.voelker" if final_cut_approved else "",
                "reviewed_at": "2026-02-13T12:00:00Z" if final_cut_approved else "",
                "notes": "test",
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (run_dir / "run_manifest.json").write_text(
        json.dumps(
            {
                "checks": {"qa_passed": True},
                "inputs": {"transcript_provider": transcript_requested},
                "fallbacks_used": {"transcript_provider_used": transcript_used, "captions_mode": captions_mode},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (run_dir / "metadata.json").write_text(
        json.dumps(
            {
                "conversion_links": [link_url],
                "conversion_link_mode": link_mode,
                "cta_variants": ["a", "b"],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def test_check_run_live_ready_when_live_links(tmp_path: Path) -> None:
    run_dir = tmp_path / "r1"
    _seed_run(run_dir, link_mode="live", link_url="https://vo3lk3r.github.io/vo3lker-admin-pages/offer?a=1")
    result = _check_run(run_dir)
    assert result["publish_ready"] is True
    assert result["monetization_live_ready"] is True


def test_check_run_not_live_ready_for_placeholder_links(tmp_path: Path) -> None:
    run_dir = tmp_path / "r2"
    _seed_run(run_dir, link_mode="placeholder", link_url="https://example.com/offer?a=1")
    result = _check_run(run_dir)
    assert result["publish_ready"] is True
    assert result["monetization_live_ready"] is False


def test_check_run_not_publish_ready_without_final_cut(tmp_path: Path) -> None:
    run_dir = tmp_path / "r3"
    _seed_run(
        run_dir,
        link_mode="live",
        link_url="https://vo3lk3r.github.io/vo3lker-admin-pages/offer?a=1",
        final_cut_approved=False,
    )
    result = _check_run(run_dir)
    assert result["publish_ready"] is False
    assert result["checks"]["final_cut_approved"] is False


def test_check_run_not_publish_ready_when_transcription_fallback_timing(tmp_path: Path) -> None:
    run_dir = tmp_path / "r4"
    _seed_run(
        run_dir,
        link_mode="live",
        link_url="https://vo3lk3r.github.io/vo3lker-admin-pages/offer?a=1",
        transcript_requested="whisper",
        transcript_used="none",
        captions_mode="fallback_script_timing",
    )
    result = _check_run(run_dir)
    assert result["publish_ready"] is False
    assert result["checks"]["transcript_provider_ok"] is False
    assert result["transcript_provider_state"] == "fallback_script_timing"


def test_check_run_publish_ready_with_transcript_soft_fail_enabled(tmp_path: Path) -> None:
    run_dir = tmp_path / "r5"
    _seed_run(
        run_dir,
        link_mode="live",
        link_url="https://vo3lk3r.github.io/vo3lker-admin-pages/offer?a=1",
        transcript_requested="whisper",
        transcript_used="none",
        captions_mode="fallback_script_timing",
    )
    result = _check_run(run_dir, transcript_soft_fail=True)
    assert result["publish_ready"] is True
    assert result["checks"]["transcript_provider_ok"] is True
    assert result["checks"]["transcript_soft_failed"] is True
