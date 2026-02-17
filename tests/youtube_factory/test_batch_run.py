from __future__ import annotations

import json

from youtube_factory.pipeline.batch_run import (
    _build_arm_schedule,
    _extract_kv,
    _load_bandit_arms,
    _resolve_core_style,
    _select_style,
)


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


def test_load_bandit_arms_reads_valid_entries(tmp_path) -> None:
    out = tmp_path / "output" / "autopilot"
    out.mkdir(parents=True, exist_ok=True)
    payload = {
        "arms": [
            {"style": "mystery_shock", "hook_prefix": "Fakt ist:", "thumbnail_variant": 2, "allocated_slots": 3},
            {"style": "invalid_style", "allocated_slots": 1},
        ]
    }
    (out / "bandit_allocator.json").write_text(json.dumps(payload), encoding="utf-8")
    arms = _load_bandit_arms(tmp_path)
    assert len(arms) == 1
    assert arms[0]["style"] == "mystery_shock"
    assert arms[0]["allocated_slots"] == 3


def test_load_bandit_arms_skips_blocked_and_zero_slots(tmp_path) -> None:
    out = tmp_path / "output" / "autopilot"
    out.mkdir(parents=True, exist_ok=True)
    payload = {
        "arms": [
            {
                "style": "mystery_shock",
                "hook_prefix": "Fakt ist:",
                "thumbnail_variant": 2,
                "allocated_slots": 0,
                "blocked": True,
            },
            {
                "style": "tech_authority",
                "hook_prefix": "Stell dir vor:",
                "thumbnail_variant": 1,
                "allocated_slots": 2,
            },
        ]
    }
    (out / "bandit_allocator.json").write_text(json.dumps(payload), encoding="utf-8")
    arms = _load_bandit_arms(tmp_path)
    assert len(arms) == 1
    assert arms[0]["style"] == "tech_authority"


def test_build_arm_schedule_respects_limit() -> None:
    arms = [
        {"style": "mystery_shock", "hook_prefix": "A", "thumbnail_variant": 1, "allocated_slots": 2},
        {"style": "tech_authority", "hook_prefix": "B", "thumbnail_variant": 2, "allocated_slots": 3},
    ]
    schedule = _build_arm_schedule(arms, 3)
    assert len(schedule) == 3
    assert schedule[0]["style"] == "mystery_shock"
