from __future__ import annotations

from youtube_factory.visuals.timeline import build_timeline


def test_timeline_builder_spans_total_duration() -> None:
    timeline = build_timeline(["A", "B", "C"], total_duration_sec=9.0)
    assert len(timeline) == 3
    assert timeline[0]["start"] == 0.0
    assert abs(float(timeline[-1]["end"]) - 9.0) < 1e-6
