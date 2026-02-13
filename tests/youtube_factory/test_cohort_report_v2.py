from __future__ import annotations

from tools.youtube_cohort_report import _build


def test_cohort_report_includes_weekly_and_override_rates() -> None:
    manifests = [
        {
            "timestamp_utc": "2026-02-13T05:00:00+00:00",
            "inputs": {"style": "tech_authority", "topic_text": "A"},
            "checks": {"qa_passed": True, "qa_metrics": {"quality_score": 100, "checks": {"override_consistency_ok": True}}},
        },
        {
            "timestamp_utc": "2026-02-12T05:00:00+00:00",
            "inputs": {"style": "tech_authority", "topic_text": "B"},
            "checks": {"qa_passed": False, "qa_metrics": {"quality_score": 80, "checks": {"override_consistency_ok": False}}},
        },
    ]
    out = _build(manifests)
    assert "weekly_cohorts" in out
    assert out["style_cohorts"][0]["style"] == "tech_authority"
    assert "override_consistency_rate" in out["style_cohorts"][0]

