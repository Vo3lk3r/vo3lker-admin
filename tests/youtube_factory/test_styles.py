from __future__ import annotations

import pytest

from youtube_factory.styles import STYLE_PROFILES, get_style_profile


def test_known_styles_present() -> None:
    assert {"mystery_shock", "spiritual_deep", "urban_impact", "tech_authority"}.issubset(set(STYLE_PROFILES.keys()))


def test_get_style_profile_unknown_raises() -> None:
    with pytest.raises(ValueError):
        get_style_profile("unknown_style")
