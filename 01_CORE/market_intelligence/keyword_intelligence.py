from __future__ import annotations

from typing import Dict, List


class KeywordIntelligence:
    def analyze(self, keywords: List[Dict[str, object]]) -> List[Dict[str, object]]:
        intel: List[Dict[str, object]] = []
        for kw in keywords:
            volume = float(kw.get("volume", 0.0))
            intent = float(kw.get("intent", 0.0))
            difficulty = float(kw.get("difficulty", 1.0))
            score = (volume * 0.4) + (intent * 0.5) - (difficulty * 0.3)
            intel.append({
                "keyword": kw.get("keyword", ""),
                "keyword_score": round(score, 4),
                "raw": dict(kw),
            })
        intel.sort(key=lambda x: float(x["keyword_score"]), reverse=True)
        return intel
