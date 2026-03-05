from __future__ import annotations

from typing import Dict, List


class TrendScanner:
    def scan(self, trend_inputs: List[Dict[str, object]]) -> List[Dict[str, object]]:
        trends: List[Dict[str, object]] = []
        for item in trend_inputs:
            growth = float(item.get("growth", 0.0))
            velocity = float(item.get("velocity", 0.0))
            sustainability = float(item.get("sustainability", 0.0))
            score = (growth * 0.5) + (velocity * 0.3) + (sustainability * 0.2)
            trends.append({
                "name": item.get("name", "unknown"),
                "trend_score": round(score, 4),
                "raw": dict(item),
            })
        trends.sort(key=lambda x: float(x["trend_score"]), reverse=True)
        return trends
