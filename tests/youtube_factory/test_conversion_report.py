from __future__ import annotations

from tools.youtube_conversion_report import _build


def test_conversion_report_flags_low_signal() -> None:
    payload = _build(
        events=[{"run_id": "r1", "event": "click", "value": 0.0}],
        manifests=[{"outputs": {"upload_kit": {"links": "upload_kit/links.txt"}}}],
    )
    assert payload["events_total"] == 1
    assert payload["clicks"] == 1
    assert payload["conversion_readiness"] < 100
    assert "insufficient_click_volume" in payload["blockers"]


def test_conversion_report_with_sales_metrics() -> None:
    events = [
        {"run_id": "r1", "event": "click", "value": 0.0},
        {"run_id": "r1", "event": "click", "value": 0.0},
        {"run_id": "r1", "event": "lead", "value": 0.0},
        {"run_id": "r1", "event": "sale", "value": 49.0},
    ]
    manifests = [
        {"outputs": {"upload_kit": {"links": "upload_kit/links.txt"}}},
        {"outputs": {"upload_kit": {"links": "upload_kit/links.txt"}}},
    ]
    payload = _build(events=events, manifests=manifests)
    assert payload["sales"] == 1
    assert payload["revenue_total"] == 49.0
    assert payload["click_to_lead_rate"] == 0.5
    assert payload["lead_to_sale_rate"] == 1.0
