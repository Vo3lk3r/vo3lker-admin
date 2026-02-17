from __future__ import annotations

from tools.youtube_live_capture_plan import _build


def test_live_capture_plan_builds_commands_from_live_ready_runs() -> None:
    payload = _build(
        publish_readiness={"top_live_ready_runs": ["20260213_111111"], "top_ready_runs": ["20260213_222222"]},
        conversion_live={"events_total": 1, "sales": 0},
        min_live_events=10,
        min_live_sales=1,
        limit_runs=1,
    )
    assert payload["status"] == "collect_live_signal"
    assert payload["candidate_runs"] == ["20260213_111111"]
    assert payload["need_events"] == 9
    assert payload["need_sales"] == 1
    assert len(payload["commands"]) >= 3
