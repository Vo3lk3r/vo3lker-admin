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
