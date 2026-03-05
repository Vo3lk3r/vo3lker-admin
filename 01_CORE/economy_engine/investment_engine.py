from __future__ import annotations

from typing import Dict, List


class InvestmentEngine:
    def __init__(self) -> None:
        self._investments: List[Dict[str, object]] = []

    def propose(self, name: str, capital: float, expected_return: float, risk_score: float) -> Dict[str, object]:
        proposal = {
            "name": name,
            "capital": float(capital),
            "expected_return": float(expected_return),
            "risk_score": float(risk_score),
        }
        self._investments.append(proposal)
        return dict(proposal)

    def proposals(self) -> List[Dict[str, object]]:
        return [dict(item) for item in self._investments]
