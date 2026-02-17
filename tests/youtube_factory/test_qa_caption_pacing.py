from __future__ import annotations

from pathlib import Path

from youtube_factory.qa.engine import analyze_caption_pacing


def test_caption_pacing_ok(tmp_path: Path) -> None:
    srt = tmp_path / "captions.srt"
    srt.write_text(
        "1\n00:00:00,000 --> 00:00:02,000\nKurzer Satz.\n\n"
        "2\n00:00:02,000 --> 00:00:04,500\nNoch ein gut lesbarer Satz.\n",
        encoding="utf-8",
    )
    stats = analyze_caption_pacing(srt)
    assert stats["segments"] == 2
    assert stats["pacing_ok"] is True


def test_caption_pacing_too_fast(tmp_path: Path) -> None:
    srt = tmp_path / "captions.srt"
    srt.write_text(
        "1\n00:00:00,000 --> 00:00:00,300\n" "Das ist ein extrem langer Textblock fuer nur 300 Millisekunden.\n",
        encoding="utf-8",
    )
    stats = analyze_caption_pacing(srt)
    assert stats["segments"] == 1
    assert stats["pacing_ok"] is False
