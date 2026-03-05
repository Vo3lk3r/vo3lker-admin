from __future__ import annotations

from typing import Dict, List


class NicheFinder:
    def detect(self, markets: List[Dict[str, object]]) -> List[Dict[str, object]]:
        niches: List[Dict[str, object]] = []
        for market in markets:
            demand = float(market.get("demand", 0.0))
            competition = float(market.get("competition", 1.0))
            accessibility = float(market.get("accessibility", 0.0))
            score = (demand * 0.5) + (accessibility * 0.3) - (competition * 0.4)
            if score > 0.25:
                niches.append({
                    "name": market.get("name", "unknown"),
                    "niche_score": round(score, 4),
                    "raw": dict(market),
                })
        niches.sort(key=lambda x: float(x["niche_score"]), reverse=True)
        return niches
