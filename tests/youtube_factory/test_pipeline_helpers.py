from __future__ import annotations

from pathlib import Path

from youtube_factory.packaging.engine import build_metadata
from youtube_factory.pipeline.run import _evaluate_override_consistency, _read_topic, _style_alias


def test_read_topic_strips_markdown_heading(tmp_path: Path) -> None:
    topic_file = tmp_path / "topic.md"
    topic_file.write_text("# Thema\nWarum Prozesse gewinnen.\n", encoding="utf-8")
    assert _read_topic(topic_file) == "Warum Prozesse gewinnen."


def test_metadata_contains_minimum_titles() -> None:
    meta = build_metadata("Klare Prozesse", [{"start": 0.0, "end": 1.0, "text": "Hook"}])
    assert len(meta["title_suggestions"]) >= 10
    assert isinstance(meta["hashtags"], list)


def test_override_consistency_ok_when_overrides_match() -> None:
    result = _evaluate_override_consistency(
        script="Fakt ist: Test Hook\nSetup\nPayoff\nCTA",
        hook_prefix_override="Fakt ist:",
        thumbnail_variant_prefer=2,
        thumbnail_selection={"selected_variant": 2},
    )
    assert result["override_consistency_ok"] is True
    assert result["reasons"] == []


def test_override_consistency_fails_when_thumbnail_mismatch() -> None:
    result = _evaluate_override_consistency(
        script="Fakt ist: Test Hook\nSetup\nPayoff\nCTA",
        hook_prefix_override="Fakt ist:",
        thumbnail_variant_prefer=3,
        thumbnail_selection={"selected_variant": 1},
    )
    assert result["override_consistency_ok"] is False
    assert "thumbnail_variant_override_not_applied" in result["reasons"]


def test_style_alias_maps_zinny_clean_to_factory_style() -> None:
    assert _style_alias("zinny_educational_clean") == "tech_authority"
