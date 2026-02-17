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
    assert Path(result["links"]).exists()
    assert Path(result["cta_plan"]).exists()
    assert Path(result["pinned_comment"]).exists()


def test_build_metadata_includes_conversion_links_when_cta_base_set(monkeypatch) -> None:
    monkeypatch.setenv("VO3LK3R_CTA_BASE_URL", "https://example.com")
    metadata = build_metadata(
        "KI Automatisierung", [{"start": 0.0, "end": 1.0, "text": "Hook"}], style="tech_authority", run_id="run123"
    )
    links = metadata.get("conversion_links", [])
    assert len(links) == 2
    assert "utm_campaign=run123" in links[0]


def test_build_metadata_omits_conversion_links_without_cta_base(monkeypatch) -> None:
    monkeypatch.delenv("VO3LK3R_CTA_BASE_URL", raising=False)
    metadata = build_metadata(
        "KI Automatisierung", [{"start": 0.0, "end": 1.0, "text": "Hook"}], style="tech_authority"
    )
    links = metadata.get("conversion_links", [])
    assert len(links) == 2
    assert links[0].startswith("https://example.com/")
    assert metadata.get("conversion_link_mode") == "placeholder"
