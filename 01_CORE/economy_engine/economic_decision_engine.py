from __future__ import annotations

from typing import Dict, List


class EconomicDecisionEngine:
    def select_investments(self, proposals: List[Dict[str, object]], max_risk: float = 0.7) -> List[Dict[str, object]]:
        accepted = [item for item in proposals if float(item.get("risk_score", 1.0)) <= max_risk]
        accepted.sort(key=lambda x: float(x.get("expected_return", 0.0)), reverse=True)
        return accepted

    def should_expand(self, profit_margin: float, average_roi: float) -> bool:
        return profit_margin >= 0.2 and average_roi >= 0.15
