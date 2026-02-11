from __future__ import annotations

from pathlib import Path

from youtube_factory.packaging.engine import build_metadata
from youtube_factory.pipeline.run import _read_topic


def test_read_topic_strips_markdown_heading(tmp_path: Path) -> None:
    topic_file = tmp_path / "topic.md"
    topic_file.write_text("# Thema\nWarum Prozesse gewinnen.\n", encoding="utf-8")
    assert _read_topic(topic_file) == "Warum Prozesse gewinnen."


def test_metadata_contains_minimum_titles() -> None:
    meta = build_metadata("Klare Prozesse", [{"start": 0.0, "end": 1.0, "text": "Hook"}])
    assert len(meta["title_suggestions"]) >= 10
    assert isinstance(meta["hashtags"], list)
