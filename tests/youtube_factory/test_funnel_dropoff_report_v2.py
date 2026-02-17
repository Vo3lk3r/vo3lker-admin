from __future__ import annotations

from tools.youtube_funnel_dropoff_report import _build


def test_funnel_dropoff_report_has_style_breakdown_and_confidence() -> None:
    conversion = {
        "clicks": 10,
        "leads": 4,
        "sales": 2,
        "click_to_lead_rate": 0.4,
        "lead_to_sale_rate": 0.5,
        "sale_per_click_rate": 0.2,
        "top_winners": [
            {"run_id": "r1", "style": "tech_authority", "clicks": 4, "leads": 2, "sales": 1, "revenue": 49},
            {"run_id": "r2", "style": "mystery_shock", "clicks": 3, "leads": 1, "sales": 1, "revenue": 39},
        ],
    }
    out = _build(conversion)
    assert out["analysis_confidence"] > 0
    assert out["style_breakdown"]
    assert "style" in out["style_breakdown"][0]

