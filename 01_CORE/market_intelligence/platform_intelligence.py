from __future__ import annotations

from typing import Dict, List


class PlatformIntelligence:
    def analyze(self, platforms: List[Dict[str, object]]) -> List[Dict[str, object]]:
        ranked: List[Dict[str, object]] = []
        for p in platforms:
            reach = float(p.get("reach", 0.0))
            cpm = float(p.get("cpm", 1.0))
            conversion = float(p.get("conversion", 0.0))
            score = (reach * 0.4) + (conversion * 0.5) - (cpm * 0.2)
            ranked.append({
                "platform": p.get("platform", "unknown"),
                "platform_score": round(score, 4),
                "raw": dict(p),
            })
        ranked.sort(key=lambda x: float(x["platform_score"]), reverse=True)
        return ranked
