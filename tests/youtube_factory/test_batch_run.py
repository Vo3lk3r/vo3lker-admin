from __future__ import annotations

import json

from youtube_factory.pipeline.batch_run import _extract_kv, _resolve_core_style, _select_style


def test_extract_kv_reads_expected_value() -> None:
    stdout = "run_id=20260212_125603\ndist=C:\\repo\\dist\\20260212_125603\nqa=PASS"
    assert _extract_kv(stdout, "run_id") == "20260212_125603"
    assert _extract_kv(stdout, "qa") == "PASS"


def test_extract_kv_returns_empty_for_missing_key() -> None:
    stdout = "foo=bar"
    assert _extract_kv(stdout, "run_id") == ""


def test_select_style_uses_explicit_style() -> None:
    assert _select_style("topic", "tech_authority", 1) == "tech_authority"


def test_select_style_auto_returns_supported_style() -> None:
    style = _select_style("Warum klare Prozesse helfen", "auto", 3)
    assert style in {"tech_authority", "mystery_shock", "urban_impact", "spiritual_deep"}


def test_select_style_auto_can_use_custom_core_style() -> None:
    styles = [_select_style("Warum klare Prozesse helfen", "auto", i, core_style="mystery_shock") for i in range(1, 40)]
    assert "mystery_shock" in styles


def test_resolve_core_style_prefers_revenue_winner(tmp_path) -> None:
    out = tmp_path / "output" / "autopilot"
    out.mkdir(parents=True, exist_ok=True)
    winner = {
        "decision": "scale_top_winners",
        "winners": [{"run_id": "r1", "style": "urban_impact"}],
    }
    (out / "revenue_winner_pick.json").write_text(json.dumps(winner), encoding="utf-8")
    assert _resolve_core_style(tmp_path) == "urban_impact"
