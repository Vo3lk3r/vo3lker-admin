from __future__ import annotations

from datetime import datetime

from tools.youtube_gate_weekly_delta import _build


def test_weekly_delta_holds_when_no_previous_week_data() -> None:
    current = {
        "decision": "defer",
        "reason": "blindspot_blocks_scale",
        "current_thresholds": {"publish_ready_rate": 0.2, "live_ready_rate": 0.0},
    }
    payload, snapshot = _build(current=current, history=[], now=datetime(2026, 2, 12), run_id="r1")
    assert payload["decision"] == "hold_until_blindspot_clears"
    assert payload["delta_vs_previous_week"]["publish_ready_rate"] == 0.0
    assert snapshot["run_id"] == "r1"


def test_weekly_delta_detects_positive_change() -> None:
    current = {
        "decision": "escalate_next_week",
        "reason": "current_thresholds_met",
        "current_thresholds": {"publish_ready_rate": 0.25, "live_ready_rate": 0.1},
    }
    history = [
        {
            "timestamp_utc": "2026-02-01T10:00:00+00:00",
            "publish_ready_rate": 0.2,
            "live_ready_rate": 0.05,
        }
    ]
    payload, _ = _build(current=current, history=history, now=datetime(2026, 2, 12), run_id="r2")
    assert payload["decision"] == "raise_next_week_thresholds"
    assert payload["delta_vs_previous_week"]["publish_ready_rate"] == 0.05
