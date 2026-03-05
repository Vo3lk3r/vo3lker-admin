from __future__ import annotations

from typing import Dict


class OpportunityScoring:
    def score(self, signal: Dict[str, object]) -> Dict[str, object]:
        trend = float(signal.get("trend_score", 0.0))
        niche = float(signal.get("niche_score", 0.0))
        keyword = float(signal.get("keyword_score", 0.0))
        product = float(signal.get("product_score", 0.0))
        audience = float(signal.get("audience_score", 0.0))
        platform = float(signal.get("platform_score", 0.0))

        total = (trend * 0.2) + (niche * 0.2) + (keyword * 0.15) + (product * 0.2) + (audience * 0.15) + (platform * 0.1)
        if total >= 0.7:
            level = "high"
        elif total >= 0.4:
            level = "medium"
        else:
            level = "low"

        return {
            "opportunity_score": round(total, 4),
            "opportunity_level": level,
        }
