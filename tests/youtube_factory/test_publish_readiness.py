from __future__ import annotations

import json
from pathlib import Path

from tools.youtube_publish_readiness import _check_run


def _seed_run(run_dir: Path, *, link_mode: str) -> None:
    upload_kit = run_dir / "upload_kit"
    upload_kit.mkdir(parents=True, exist_ok=True)
    (upload_kit / "links.txt").write_text("https://example.com/offer?a=1", encoding="utf-8")
    (upload_kit / "chapters.txt").write_text("00:00 Hook", encoding="utf-8")
    (run_dir / "QA_REPORT.md").write_text("Status: **PASS**", encoding="utf-8")
    (run_dir / "run_manifest.json").write_text(
        json.dumps({"checks": {"qa_passed": True}}, ensure_ascii=False),
        encoding="utf-8",
    )
    (run_dir / "metadata.json").write_text(
        json.dumps(
            {
                "conversion_links": ["https://example.com/offer?a=1"],
                "conversion_link_mode": link_mode,
                "cta_variants": ["a", "b"],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def test_check_run_live_ready_when_live_links(tmp_path: Path) -> None:
    run_dir = tmp_path / "r1"
    _seed_run(run_dir, link_mode="live")
    result = _check_run(run_dir)
    assert result["publish_ready"] is True
    assert result["monetization_live_ready"] is True


def test_check_run_not_live_ready_for_placeholder_links(tmp_path: Path) -> None:
    run_dir = tmp_path / "r2"
    _seed_run(run_dir, link_mode="placeholder")
    result = _check_run(run_dir)
    assert result["publish_ready"] is True
    assert result["monetization_live_ready"] is False
