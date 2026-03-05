from __future__ import annotations

from typing import Dict, List


class ProductIntelligence:
    def find_products(self, products: List[Dict[str, object]]) -> List[Dict[str, object]]:
        ranked: List[Dict[str, object]] = []
        for p in products:
            demand = float(p.get("demand", 0.0))
            margin = float(p.get("margin", 0.0))
            saturation = float(p.get("saturation", 1.0))
            score = (demand * 0.4) + (margin * 0.4) - (saturation * 0.3)
            ranked.append({
                "product": p.get("name", "unknown"),
                "product_score": round(score, 4),
                "raw": dict(p),
            })
        ranked.sort(key=lambda x: float(x["product_score"]), reverse=True)
        return ranked
