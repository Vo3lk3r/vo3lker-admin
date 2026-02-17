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
    assert "quality_score_below_92" in report["blockers"]


def test_audit_handles_empty_manifests() -> None:
    report = _audit([])
    assert report["runs"] == 0
    assert "no_recent_runs" in report["blockers"]


def test_audit_reports_oauth_and_conversion_blockers(monkeypatch) -> None:
    monkeypatch.setenv("VO3LK3R_YT_OAUTH_REQUIRED", "1")
    for key in (
        "YOUTUBE_CLIENT_ID",
        "YOUTUBE_CLIENT_SECRET",
        "YOUTUBE_REFRESH_TOKEN",
        "VO3LK3R_CTA_BASE_URL",
    ):
        monkeypatch.delenv(key, raising=False)

    report = _audit(
        [
            {
                "inputs": {"style": "tech_authority"},
                "outputs": {"upload_kit": {"dir": "upload_kit"}},
                "checks": {
                    "qa_passed": True,
                    "qa_metrics": {
                        "quality_score": 95,
                        "hook": {"hook_score": 85},
                        "captions": {"max_cps": 18},
                    },
                },
            }
        ]
    )
    assert "youtube_oauth_not_configured" in report["blockers"]
    assert "conversion_base_url_not_configured" in report["blockers"]
    assert "utm_links_coverage_below_80pct" in report["blockers"]


def test_audit_accepts_oauth_and_link_coverage(monkeypatch) -> None:
    monkeypatch.setenv("YOUTUBE_CLIENT_ID", "x")
    monkeypatch.setenv("YOUTUBE_CLIENT_SECRET", "y")
    monkeypatch.setenv("YOUTUBE_REFRESH_TOKEN", "z")
    monkeypatch.setenv("VO3LK3R_CTA_BASE_URL", "https://example.com")
    report = _audit(
        [
            {
                "inputs": {"style": "tech_authority"},
                "outputs": {
                    "upload_kit": {
                        "dir": "upload_kit",
                        "links": "upload_kit/links.txt",
                        "chapters": "upload_kit/chapters.txt",
                    }
                },
                "checks": {
                    "qa_passed": True,
                    "qa_metrics": {
                        "quality_score": 95,
                        "hook": {"hook_score": 85},
                        "captions": {"max_cps": 18},
                    },
                },
            },
            {
                "inputs": {"style": "spiritual_deep"},
                "outputs": {
                    "upload_kit": {
                        "dir": "upload_kit",
                        "links": "upload_kit/links.txt",
                        "chapters": "upload_kit/chapters.txt",
                    }
                },
                "checks": {
                    "qa_passed": True,
                    "qa_metrics": {
                        "quality_score": 94,
                        "hook": {"hook_score": 84},
                        "captions": {"max_cps": 17},
                    },
                },
            },
        ]
    )
    assert "youtube_oauth_not_configured" not in report["blockers"]
    assert "utm_links_coverage_below_80pct" not in report["blockers"]
    assert report["runs_with_links"] == 2
    assert report["high_quality_rate"] >= 0.8
