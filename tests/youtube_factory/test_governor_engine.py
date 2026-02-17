from __future__ import annotations

from youtube_factory.packaging.engine import (
    build_governor_sections,
    normalize_video_brief,
    render_governor_output,
)


def test_normalize_video_brief_defaults_and_hard_block() -> None:
    out = normalize_video_brief({}, topic_fallback="")
    assert out["hard_block"] is True
    assert out["video_length"] == "mid_3_8m"
    assert out["language"] == "de"
    assert out["goal"] == "educate"
    assert len(out["assumptions_used"]) <= 3


def test_normalize_video_brief_high_risk_from_flags() -> None:
    out = normalize_video_brief(
        {
            "topic_or_niche": "ETF Strategie fuer Anfaenger",
            "constraints": {"compliance_flags": ["finance"]},
        }
    )
    assert out["hard_block"] is False
    assert out["risk_level"] == "high"


def test_build_governor_sections_has_exactly_eight_sections_and_variant_titles() -> None:
    payload = build_governor_sections(
        {
            "topic_or_niche": "Klare Prozesse fuer Solo-Founder",
            "video_length": "mid_3_8m",
            "goal": "educate",
            "style": "zinny_educational_clean",
        },
        qa_metrics={"checks": {"hook_ok": True, "lufs_ok": True}},
    )
    sections = payload["sections"]
    assert isinstance(sections, list)
    assert len(sections) == 8
    yt_pack = sections[6]["content"]
    titles = yt_pack["titles_de"]
    assert len(titles) == 5
    assert all(str(t).startswith("Variante ") for t in titles)


def test_build_governor_sections_fix_plan_uses_priority_order() -> None:
    payload = build_governor_sections(
        {"topic_or_niche": "Rechtssichere KI-Nutzung", "constraints": {"compliance_flags": ["legal"]}},
        qa_metrics={
            "checks": {
                "hook_ok": False,
                "lufs_ok": False,
                "compliance_ok": False,
                "cta_ok": False,
            }
        },
    )
    fixes = payload["sections"][5]["content"]["fix_plan"]
    assert fixes
    assert "Riskante Claims entfernen" in fixes[0]


def test_render_governor_output_numbered_sections() -> None:
    payload = build_governor_sections({"topic_or_niche": "AI Workflow fuer Creator"})
    rendered = render_governor_output(payload)
    assert "1) Kurzfassung (DE)" in rendered
    assert "8) Next action options" in rendered
