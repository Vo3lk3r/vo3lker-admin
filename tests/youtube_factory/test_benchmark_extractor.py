from __future__ import annotations

from pathlib import Path

from youtube_factory.benchmark.extractor import build_style_overrides, parse_channel_benchmarks


def test_parse_channel_benchmarks_reads_channels(tmp_path: Path) -> None:
    md = tmp_path / "bench.md"
    md.write_text(
        "\n".join(
            [
                "- `MaskedCreator2099`",
                "- Channel: https://www.youtube.com/@MaskedCreator2099",
                "- Video: https://www.youtube.com/watch?v=aaa111",
                "- Video: https://www.youtube.com/watch?v=bbb222",
            ]
        ),
        encoding="utf-8",
    )
    items = parse_channel_benchmarks(md)
    assert len(items) == 1
    assert items[0].style == "mystery_shock"
    assert len(items[0].video_urls) == 2


def test_build_style_overrides_contains_script_and_metadata(tmp_path: Path) -> None:
    md = tmp_path / "bench.md"
    md.write_text(
        "\n".join(
            [
                "- `everlast AI`",
                "- Channel: https://www.youtube.com/@everlastai",
                "- Video: https://www.youtube.com/watch?v=123",
                "- Video: https://www.youtube.com/watch?v=456",
            ]
        ),
        encoding="utf-8",
    )
    items = parse_channel_benchmarks(md)
    overrides = build_style_overrides(items)
    assert "tech_authority" in overrides
    assert "script" in overrides["tech_authority"]
    assert "metadata" in overrides["tech_authority"]
