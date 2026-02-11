from __future__ import annotations

from youtube_factory.packaging.engine import build_metadata, build_title_suggestions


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
