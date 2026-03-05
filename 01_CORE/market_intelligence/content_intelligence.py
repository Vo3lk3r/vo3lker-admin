from __future__ import annotations

from typing import Dict, List


class ContentIntelligence:
    def detect_viral(self, content_items: List[Dict[str, object]]) -> List[Dict[str, object]]:
        viral: List[Dict[str, object]] = []
        for item in content_items:
            views = float(item.get("views", 0.0))
            engagement = float(item.get("engagement", 0.0))
            share_rate = float(item.get("share_rate", 0.0))
            score = (views * 0.2) + (engagement * 0.5) + (share_rate * 0.3)
            if score > 0.5:
                viral.append({
                    "title": item.get("title", "untitled"),
                    "viral_score": round(score, 4),
                    "raw": dict(item),
                })
        viral.sort(key=lambda x: float(x["viral_score"]), reverse=True)
        return viral
