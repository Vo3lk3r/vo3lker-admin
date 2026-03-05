from __future__ import annotations

from typing import Dict


class RiskAssessment:
    def __init__(self) -> None:
        self._weights = {
            "destructive": 40,
            "network": 20,
            "sensitive": 25,
            "external": 15,
        }

    def assess(self, action: Dict[str, object]) -> Dict[str, object]:
        score = 0
        flags = []

        for key, weight in self._weights.items():
            if bool(action.get(key)):
                score += weight
                flags.append(key)

        score = min(score, 100)
        if score >= 70:
            level = "high"
        elif score >= 35:
            level = "medium"
        else:
            level = "low"

        return {
            "risk_score": score,
            "risk_level": level,
            "flags": flags,
        }
