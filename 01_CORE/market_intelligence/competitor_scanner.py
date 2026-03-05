from __future__ import annotations

from typing import Dict, List


class CompetitorScanner:
    def analyze(self, competitors: List[Dict[str, object]]) -> Dict[str, object]:
        mapped: List[Dict[str, object]] = []
        for c in competitors:
            strength = float(c.get("strength", 0.5))
            price_power = float(c.get("price_power", 0.5))
            moat = float(c.get("moat", 0.5))
            threat = (strength * 0.5) + (price_power * 0.3) + (moat * 0.2)
            mapped.append({
                "name": c.get("name", "unknown"),
                "threat_score": round(threat, 4),
                "raw": dict(c),
            })
        mapped.sort(key=lambda x: float(x["threat_score"]), reverse=True)
        return {
            "threats": mapped,
            "top_competitor": mapped[0]["name"] if mapped else None,
        }
