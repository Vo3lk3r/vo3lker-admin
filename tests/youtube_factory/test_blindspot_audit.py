from __future__ import annotations

from tools.youtube_blindspot_audit import _build


def test_blindspot_blocks_scale_when_live_signal_missing() -> None:
    payload = _build(
        quality={"runs": 3, "pass_rate": 0.5},
        monetization={"monetization_readiness": 70},
        conversion_all={"conversion_readiness": 65},
        conversion_live={"events_total": 2, "sales": 0},
        publish_readiness={"publish_ready_rate": 0.4, "live_ready_rate": 0.1},
        live_signal_gate={"ok": False, "decision": "insufficient_live_signal"},
        tooling={"executables": {"ffmpeg": False}},
    )
    assert payload["decision"] == "block_scale"
    assert payload["high_count"] >= 1
    assert payload["risk_score"] >= 40


def test_blindspot_scale_ready_when_core_metrics_are_good() -> None:
    payload = _build(
        quality={"runs": 12, "pass_rate": 0.92},
        monetization={"monetization_readiness": 92},
        conversion_all={"conversion_readiness": 88},
        conversion_live={"events_total": 20, "sales": 3},
        publish_readiness={"publish_ready_rate": 0.85, "live_ready_rate": 0.8},
        live_signal_gate={"ok": True, "decision": "scale_allowed"},
        tooling={"executables": {"ffmpeg": True}},
    )
    assert payload["decision"] == "scale_ready"
    assert payload["high_count"] == 0
    assert payload["risk_score"] <= 10
