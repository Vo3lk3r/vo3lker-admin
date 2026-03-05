from __future__ import annotations

from typing import Dict, List


class MarketSignals:
    def synthesize(
        self,
        trend: Dict[str, object],
        niche: Dict[str, object],
        keyword: Dict[str, object],
        product: Dict[str, object],
        audience: Dict[str, object],
        platform: Dict[str, object],
    ) -> Dict[str, object]:
        return {
            "trend_score": float(trend.get("trend_score", 0.0)),
            "niche_score": float(niche.get("niche_score", 0.0)),
            "keyword_score": float(keyword.get("keyword_score", 0.0)),
            "product_score": float(product.get("product_score", 0.0)),
            "audience_score": float(audience.get("audience_score", 0.0)),
            "platform_score": float(platform.get("platform_score", 0.0)),
        }

    def top_or_empty(self, items: List[Dict[str, object]]) -> Dict[str, object]:
        return dict(items[0]) if items else {}
