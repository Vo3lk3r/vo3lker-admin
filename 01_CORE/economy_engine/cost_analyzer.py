from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List


class CostAnalyzer:
    def __init__(self) -> None:
        self._entries: List[Dict[str, object]] = []

    def add_cost(self, cost_type: str, amount: float, fixed: bool = False) -> Dict[str, object]:
        entry = {
            "cost_type": cost_type,
            "amount": float(amount),
            "fixed": bool(fixed),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        self._entries.append(entry)
        return dict(entry)

    def total_cost(self) -> float:
        return float(sum(float(item["amount"]) for item in self._entries))

    def breakdown(self) -> Dict[str, float]:
        by_type: Dict[str, float] = {}
        for item in self._entries:
            key = str(item["cost_type"])
            by_type[key] = by_type.get(key, 0.0) + float(item["amount"])
        return by_type

    def entries(self) -> List[Dict[str, object]]:
        return [dict(item) for item in self._entries]
