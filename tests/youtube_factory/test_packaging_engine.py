from __future__ import annotations

from pathlib import Path

from youtube_factory.packaging.engine import build_metadata, build_title_suggestions, write_upload_kit


def test_title_suggestions_count() -> None:
    titles = build_title_suggestions("KI Automatisierung", style="tech_authority", count=24)
    assert len(titles) >= 20


def test_metadata_contains_variants() -> None:
    metadata = build_metadata(
        "KI Automatisierung", [{"start": 0.0, "end": 1.0, "text": "Hook"}], style="tech_authority"
    )
    assert len(metadata["title_suggestions"]) >= 20
    assert len(metadata["description_variants"]) >= 3
    assert len(metadata["cta_variants"]) >= 3
    assert metadata["style"] == "tech_authority"


def test_title_normalization_avoids_double_warum() -> None:
    titles = build_title_suggestions("Warum Prozesse helfen", style="tech_authority", count=24)
    assert not any("Warum Warum" in t for t in titles)
    assert not any("über Warum " in t for t in titles)
    assert not any("mit Warum " in t for t in titles)


def test_write_upload_kit(tmp_path: Path) -> None:
    metadata = build_metadata(
        "KI Automatisierung", [{"start": 0.0, "end": 1.0, "text": "Hook"}], style="tech_authority"
    )
    result = write_upload_kit(tmp_path, metadata)
    assert Path(result["title_candidates"]).exists()
    assert Path(result["description"]).exists()
    assert Path(result["hashtags"]).exists()
    assert Path(result["chapters"]).exists()
