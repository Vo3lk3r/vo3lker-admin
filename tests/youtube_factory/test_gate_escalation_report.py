from __future__ import annotations

from datetime import datetime

from tools.youtube_gate_escalation_report import _build


def _profile() -> dict:
    return {
        "gates": {
            "publish_ready": {
                "start_date": "2026-02-12",
                "base": 0.2,
                "step": 0.05,
                "step_days": 7,
                "max": 0.7,
                "warmup_when_block_scale": 0.2,
            },
            "live_ready": {
                "start_date": "2026-02-12",
                "base": 0.05,
                "step": 0.05,
                "step_days": 14,
                "max": 0.4,
                "warmup_when_block_scale": 0.0,
            },
        }
    }


def test_gate_escalation_deferred_when_blindspot_blocks() -> None:
    payload = _build(
        profile=_profile(),
        blindspot={"decision": "block_scale"},
        publish={"publish_ready_rate": 0.9, "live_ready_rate": 0.8},
        now=datetime(2026, 2, 12),
    )
    assert payload["decision"] == "defer"
    assert payload["reason"] == "blindspot_blocks_scale"
    assert payload["current_thresholds"]["live_ready_rate"] == 0.0


def test_gate_escalation_moves_when_thresholds_are_met() -> None:
    payload = _build(
        profile=_profile(),
        blindspot={"decision": "optimize_before_scale"},
        publish={"publish_ready_rate": 0.3, "live_ready_rate": 0.1},
        now=datetime(2026, 2, 12),
    )
    assert payload["decision"] == "escalate_next_week"
