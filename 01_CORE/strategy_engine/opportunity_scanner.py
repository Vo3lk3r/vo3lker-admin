from __future__ import annotations

from typing import Dict, List


class OpportunityScanner:
    def detect(self, signals: List[Dict[str, object]]) -> List[Dict[str, object]]:
        opportunities: List[Dict[str, object]] = []
        for sig in signals:
            momentum = float(sig.get("momentum", 0.0))
            fit = float(sig.get("strategic_fit", 0.0))
            effort = float(sig.get("effort", 1.0))
            score = (momentum * 0.5) + (fit * 0.5) - (effort * 0.3)
            if score > 0.35:
                opportunities.append({
                    "name": sig.get("name", "unknown"),
                    "score": round(score, 4),
                    "signal": dict(sig),
                })
        opportunities.sort(key=lambda x: float(x["score"]), reverse=True)
        return opportunities
