from __future__ import annotations

from typing import Dict, List


class AudienceIntelligence:
    def analyze(self, segments: List[Dict[str, object]]) -> List[Dict[str, object]]:
        ranked: List[Dict[str, object]] = []
        for seg in segments:
            size = float(seg.get("size", 0.0))
            fit = float(seg.get("fit", 0.0))
            conversion = float(seg.get("conversion", 0.0))
            score = (size * 0.3) + (fit * 0.4) + (conversion * 0.3)
            ranked.append({
                "segment": seg.get("segment", "unknown"),
                "audience_score": round(score, 4),
                "raw": dict(seg),
            })
        ranked.sort(key=lambda x: float(x["audience_score"]), reverse=True)
        return ranked
