from __future__ import annotations

from tools.youtube_control_tower_16x import _build


def test_control_tower_build_returns_16_sections() -> None:
    manifests = [{"checks": {"qa_passed": True}} for _ in range(10)]
    reports = {
        "monetization_audit": {"monetization_readiness": 90},
        "conversion_report": {"conversion_readiness": 88},
        "publish_readiness": {"publish_ready_rate": 0.9},
        "blindspot_audit": {"high_count": 0},
        "cohort_report": {"style_cohorts": [{"style": "mystery_shock"}]},
        "trend_radar": {"recommended_next_style": "mystery_shock"},
        "bandit_allocator": {"arms": [{"arm_id": "a"}]},
        "profit_dashboard": {"conversion_readiness": 89},
        "live_capture_plan": {"candidate_runs": ["x"]},
        "process_hygiene": {"status": "ok"},
        "thumbnail_experiment": {"runs": 1},
    }
    out = _build(manifests, reports, repo_root=__import__("pathlib").Path("."))
    assert len(out["sections"]) == 16
    assert out["overall_score"] > 0
    assert out["decision"] in {"scale_ready", "optimize_first"}
