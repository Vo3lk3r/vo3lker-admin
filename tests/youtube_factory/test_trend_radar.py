from __future__ import annotations

from tools.youtube_trend_radar import _build


def test_trend_radar_build_has_style_and_actions() -> None:
    manifests = [
        {
            "inputs": {"style": "mystery_shock", "topic_text": "KI Automatisierung im Alltag"},
            "checks": {"qa_metrics": {"hook": {"first_line": "Unglaublich, aber wahr: KI spart Zeit"}}},
        },
        {
            "inputs": {"style": "tech_authority", "topic_text": "Prozesse fuer Selbststaendige"},
            "checks": {"qa_metrics": {"hook": {"first_line": "Fakt ist: Prozesse schlagen Chaos"}}},
        },
        {
            "inputs": {"style": "mystery_shock", "topic_text": "KI Skills 2026"},
            "checks": {"qa_metrics": {"hook": {"first_line": "Die Wahrheit ueber Skills"}}},
        },
    ]
    benchmark_titles = [
        "10 KI-Skills, die dich 2026 unersetzbar machen",
        "Das alte System ist erledigt",
    ]
    out = _build(manifests, benchmark_titles)
    assert out["runs_analyzed"] == 3
    assert out["recommended_next_style"] == "mystery_shock"
    assert out["actions"]
