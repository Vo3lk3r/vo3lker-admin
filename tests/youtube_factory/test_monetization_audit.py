from __future__ import annotations

from tools.youtube_monetization_audit import _audit


def test_audit_reports_blockers_when_data_is_weak() -> None:
    manifests = [
        {
            "inputs": {"style": "tech_authority"},
            "checks": {
                "qa_passed": False,
                "qa_metrics": {
                    "quality_score": 70,
                    "hook": {"hook_score": 60},
                    "captions": {"max_cps": 30},
                    "checks": {},
                },
            },
        }
    ]
    report = _audit(manifests)
    assert report["monetization_readiness"] < 80
    assert "qa_pass_rate_below_90pct" in report["blockers"]


def test_audit_handles_empty_manifests() -> None:
    report = _audit([])
    assert report["runs"] == 0
    assert "no_recent_runs" in report["blockers"]
