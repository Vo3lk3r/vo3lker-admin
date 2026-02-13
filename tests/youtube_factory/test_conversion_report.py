from __future__ import annotations

from tools.youtube_conversion_report import _build


def test_conversion_report_flags_low_signal() -> None:
    payload = _build(
        events=[{"run_id": "r1", "event": "click", "value": 0.0, "data_quality_tier": "live"}],
        manifests=[{"outputs": {"upload_kit": {"links": "upload_kit/links.txt"}}}],
    )
    assert payload["events_total"] == 1
    assert payload["clicks"] == 1
    assert payload["conversion_readiness"] < 100
    assert "insufficient_click_volume" in payload["blockers"]


def test_conversion_report_with_sales_metrics() -> None:
    events = [
        {"run_id": "r1", "event": "click", "value": 0.0, "data_quality_tier": "live"},
        {"run_id": "r1", "event": "click", "value": 0.0, "data_quality_tier": "imported"},
        {"run_id": "r1", "event": "lead", "value": 0.0, "data_quality_tier": "live"},
        {"run_id": "r1", "event": "sale", "value": 49.0, "data_quality_tier": "live"},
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
    assert payload["live_events_total"] == 3
    assert payload["imported_events_total"] == 1
    assert payload["top_winners"][0]["data_quality_tier"] == "live"


def test_conversion_report_tier_filter_live() -> None:
    events = [
        {"run_id": "r1", "event": "click", "value": 0.0, "data_quality_tier": "imported"},
        {"run_id": "r1", "event": "sale", "value": 99.0, "data_quality_tier": "imported"},
        {"run_id": "r2", "event": "click", "value": 0.0, "data_quality_tier": "live"},
    ]
    payload = _build(events=events, manifests=[], tier_filter="live")
    assert payload["tier_filter"] == "live"
    assert payload["events_total"] == 1
    assert payload["events_total_all_tiers"] == 3
    assert payload["live_events_total"] == 1


def test_conversion_report_alias_map_backfills_style() -> None:
    events = [{"run_id": "old_run", "event": "sale", "value": 19.0, "data_quality_tier": "live"}]
    manifests = [
        {
            "run_id": "new_run",
            "inputs": {"style": "tech_authority", "topic_text": "Topic X"},
            "checks": {"qa_metrics": {"quality_score": 100.0}, "qa_passed": True},
            "outputs": {"upload_kit": {"links": "upload_kit/links.txt"}},
        }
    ]
    payload = _build(events=events, manifests=manifests, alias_map={"old_run": "new_run"})
    assert payload["top_winners"][0]["run_id"] == "old_run"
    assert payload["top_winners"][0]["style"] == "tech_authority"
