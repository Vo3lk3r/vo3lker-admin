from __future__ import annotations

from tools.youtube_bandit_allocator import _arm_key, _build


def test_bandit_allocator_blocks_arm_with_repeated_override_failures() -> None:
    conversion = {
        "top_winners": [
            {"run_id": "r1", "style": "tech_authority", "clicks": 3, "sales": 1},
        ]
    }
    hooks = {"plan": [{"hook_prefix": "Fakt ist:"}]}
    history = {
        _arm_key("tech_authority", "Fakt ist:", 1): {"seen": 3, "fails": 2, "fail_rate": 0.667},
    }
    payload = _build(
        conversion,
        hooks,
        budget=6,
        seed=42,
        override_history=history,
        min_history_for_block=2,
        block_fail_rate=0.5,
    )
    assert payload["arms"][0]["blocked"] is True
    assert payload["arms"][0]["allocated_slots"] == 0
    assert payload["blocked_arm_ids"]


def test_bandit_allocator_keeps_arm_active_with_insufficient_history() -> None:
    conversion = {
        "top_winners": [
            {"run_id": "r1", "style": "tech_authority", "clicks": 3, "sales": 1},
        ]
    }
    hooks = {"plan": [{"hook_prefix": "Fakt ist:"}]}
    history = {
        _arm_key("tech_authority", "Fakt ist:", 1): {"seen": 1, "fails": 1, "fail_rate": 1.0},
    }
    payload = _build(
        conversion,
        hooks,
        budget=6,
        seed=42,
        override_history=history,
        min_history_for_block=2,
        block_fail_rate=0.5,
    )
    assert payload["arms"][0]["blocked"] is False
    assert payload["arms"][0]["allocated_slots"] >= 1

