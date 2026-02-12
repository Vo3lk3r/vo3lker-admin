from __future__ import annotations

from youtube_factory.captions.engine import _fmt_srt, build_caption_segments, split_caption_phrases
from youtube_factory.qa.engine import analyze_caption_pacing


def test_split_caption_phrases_creates_multiple_chunks() -> None:
    script = (
        "Das ist ein langer erster Satz mit mehreren Wörtern für die Lesbarkeit. "
        "Hier folgt ein zweiter Satz für den Rhythmus."
    )
    chunks = split_caption_phrases(script, max_words=6, max_chars=32)
    assert len(chunks) >= 3
    assert all(len(c.split()) <= 6 for c in chunks)


def test_build_caption_segments_monotonic_and_total_duration() -> None:
    segments = build_caption_segments("A. B. C. D. E.", total_duration_sec=2.0, min_segment_sec=0.8)
    assert segments[0]["start"] == 0.0
    assert float(segments[-1]["end"]) == 2.0
    for i in range(1, len(segments)):
        assert float(segments[i]["start"]) >= float(segments[i - 1]["end"])


def test_build_caption_segments_limits_max_cps_when_feasible(tmp_path) -> None:
    script = (
        "Fakt ist: Das ist ein laengerer Hook fuer saubere Lesbarkeit. "
        "Hier folgt Setup mit genug Zeichen fuer aussagekraeftige Pacing-Pruefung. "
        "Danach Payoff und ein klarer CTA fuer die Umsetzung."
    )
    segments = build_caption_segments(script, total_duration_sec=11.0, min_segment_sec=0.6, target_max_cps=24.0)
    srt = tmp_path / "captions.srt"
    lines = []
    for idx, seg in enumerate(segments, start=1):
        lines.extend(
            [
                str(idx),
                f"{_fmt_srt(float(seg['start']))} --> {_fmt_srt(float(seg['end']))}",
                str(seg["text"]),
                "",
            ]
        )
    srt.write_text("\n".join(lines), encoding="utf-8")
    stats = analyze_caption_pacing(srt)
    assert float(stats["max_cps"]) <= 24.0
