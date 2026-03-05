from __future__ import annotations

from typing import Dict, List


class OpportunityScanner:
    def scan(self, market_signals: List[Dict[str, object]]) -> List[Dict[str, object]]:
        opportunities: List[Dict[str, object]] = []
        for signal in market_signals:
            growth = float(signal.get("growth", 0.0))
            demand = float(signal.get("demand", 0.0))
            competition = float(signal.get("competition", 1.0))
            score = (growth * 0.5) + (demand * 0.4) - (competition * 0.3)
            if score > 0.4:
                opportunities.append({
                    "name": signal.get("name", "unknown"),
                    "score": round(score, 4),
                    "signal": dict(signal),
                })
        opportunities.sort(key=lambda x: float(x["score"]), reverse=True)
        return opportunities
