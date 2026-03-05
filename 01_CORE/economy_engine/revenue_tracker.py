from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List


class RevenueTracker:
    def __init__(self) -> None:
        self._entries: List[Dict[str, object]] = []

    def add_revenue(self, source: str, amount: float, category: str = "general") -> Dict[str, object]:
        entry = {
            "source": source,
            "amount": float(amount),
            "category": category,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        self._entries.append(entry)
        return dict(entry)

    def total_revenue(self) -> float:
        return float(sum(float(item["amount"]) for item in self._entries))

    def entries(self) -> List[Dict[str, object]]:
        return [dict(item) for item in self._entries]
