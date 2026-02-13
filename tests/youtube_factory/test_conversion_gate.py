from __future__ import annotations

from tools.youtube_conversion_gate import _build


def test_conversion_gate_pass() -> None:
    report = {"conversion_readiness": 90, "events_total": 12, "sales": 3, "actions": ["scale"], "blockers": []}
    out = _build(report, min_ready=85, min_events=8, min_sales=2)
    assert out["ok"] is True
    assert out["decision"] == "pass"
    assert out["failed_checks"] == []


def test_conversion_gate_fail() -> None:
    report = {"conversion_readiness": 80, "events_total": 4, "sales": 0, "actions": ["improve"], "blockers": ["x"]}
    out = _build(report, min_ready=85, min_events=8, min_sales=2)
    assert out["ok"] is False
    assert "readiness_below_threshold" in out["failed_checks"]
    assert "events_below_threshold" in out["failed_checks"]
    assert "sales_below_threshold" in out["failed_checks"]
