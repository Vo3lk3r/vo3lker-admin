from __future__ import annotations

from youtube_factory.script.engine import generate_script


def test_generate_script_differs_by_style() -> None:
    s1, _ = generate_script("Test Thema", style="mystery_shock")
    s2, _ = generate_script("Test Thema", style="spiritual_deep")
    s3, _ = generate_script("Test Thema", style="urban_impact")
    s4, _ = generate_script("Test Thema", style="tech_authority")
    assert s1 != s2
    assert s2 != s3
    assert s1 != s3
    assert s4 != s1


def test_generate_script_hook_contains_strength_signal() -> None:
    strong_terms = ["warum", "fakt", "schock", "unglaublich", "klar", "jetzt", "wahrheit", "frage", "?"]
    for style in ["mystery_shock", "spiritual_deep", "urban_impact", "tech_authority"]:
        script, _ = generate_script("Systematischer Wachstumsplan", style=style)
        hook = script.splitlines()[0].strip().lower()
        assert any(term in hook for term in strong_terms)
