from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from youtube_factory.qa.engine import (
    analyze_chapters,
    analyze_compliance_text,
    analyze_cta_link_coverage,
    analyze_editing_rhythm,
    analyze_hook,
    analyze_speech_text_quality,
    analyze_thumbnail,
    analyze_video_technical,
    derive_fail_reason_codes,
)


def test_analyze_hook_ok(tmp_path: Path) -> None:
    script = tmp_path / "script.txt"
    script.write_text("Fakt ist: Das verändert alles.\nRest", encoding="utf-8")
    result = analyze_hook(script)
    assert result["hook_ok"] is True


def test_analyze_thumbnail_ok(tmp_path: Path) -> None:
    img_path = tmp_path / "thumb.png"
    img = Image.new("RGB", (1280, 720), color=(0, 0, 0))
    for x in range(640, 1280):
        for y in range(720):
            img.putpixel((x, y), (255, 255, 255))
    img.save(img_path)
    result = analyze_thumbnail(img_path)
    assert result["thumbnail_ok"] is True


def test_analyze_chapters_quality(tmp_path: Path) -> None:
    chapters = tmp_path / "chapters.json"
    payload = [
        {"title": "Hook", "text": "A"},
        {"title": "Setup", "text": "B"},
        {"title": "Payoff", "text": "C"},
        {"title": "CTA", "text": "D"},
    ]
    chapters.write_text(json.dumps(payload), encoding="utf-8")
    result = analyze_chapters(chapters)
    assert result["chapter_quality_ok"] is True


def test_analyze_cta_link_coverage_ok(tmp_path: Path) -> None:
    (tmp_path / "upload_kit").mkdir(parents=True, exist_ok=True)
    (tmp_path / "upload_kit" / "links.txt").write_text("https://example.com/offer?a=1\n", encoding="utf-8")
    (tmp_path / "metadata.json").write_text(
        json.dumps({"description": "CTA: Jetzt starten", "conversion_links": ["https://example.com/offer"]}),
        encoding="utf-8",
    )
    result = analyze_cta_link_coverage(tmp_path)
    assert result["cta_ok"] is True


def test_analyze_compliance_text_detects_risky_claims(tmp_path: Path) -> None:
    script = tmp_path / "script.txt"
    metadata = tmp_path / "metadata.json"
    script.write_text("Das ist garantiert und ohne Risiko.", encoding="utf-8")
    metadata.write_text(json.dumps({"description": "Sicher reich in 1 Tag"}), encoding="utf-8")
    result = analyze_compliance_text(script, metadata)
    assert result["compliance_ok"] is False
    assert result["risk_hits"]


def test_analyze_speech_text_quality_detects_overlong_sentences(tmp_path: Path) -> None:
    script = tmp_path / "script.txt"
    script.write_text(
        "Das ist ein extrem langer Satz mit sehr vielen Woertern der unnoetig kompliziert wirkt und kaum Luft laesst."
        "Noch ein extrem langer Satz der ebenfalls viel zu lang ist und dadurch schwer verstaendlich wird.",
        encoding="utf-8",
    )
    result = analyze_speech_text_quality(script)
    assert result["speech_ok"] is False
    assert result["avg_words_per_sentence"] > 16.0


def test_analyze_video_technical_missing_files() -> None:
    result = analyze_video_technical(Path("missing16.mp4"), Path("missing9.mp4"), 10.0)
    assert result["video_tech_ok"] is False


def test_analyze_editing_rhythm_flags_sparse_structure() -> None:
    chapters = {"count": 1}
    pacing = {"segments": 2}
    result = analyze_editing_rhythm(chapters, pacing, 90.0)
    assert result["editing_ok"] is False


def test_derive_fail_reason_codes_maps_checks() -> None:
    checks = {
        "thumbnail_ok": False,
        "speech_ok": False,
        "video_tech_ok": False,
        "editing_ok": True,
    }
    codes = derive_fail_reason_codes(checks, ["video_16x9.mp4"])
    assert "ARTIFACTS_MISSING" in codes
    assert "IMG_THUMBNAIL_LOW_QUALITY" in codes
    assert "SPEECH_READABILITY_LOW" in codes
    assert "VIDEO_TECHNICAL_INVALID" in codes
