from __future__ import annotations

from typing import Dict


class RiskAnalyzer:
    def analyze(self, proposal: Dict[str, object]) -> Dict[str, object]:
        risk = max(0.0, min(1.0, float(proposal.get("risk_score", 0.5))))
        if risk >= 0.75:
            level = "high"
        elif risk >= 0.4:
            level = "medium"
        else:
            level = "low"
        return {
            "risk": risk,
            "risk_level": level,
        }
