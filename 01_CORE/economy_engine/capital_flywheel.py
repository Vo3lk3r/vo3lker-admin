from __future__ import annotations

from typing import Dict


class CapitalFlywheel:
    @staticmethod
    def project_next_capital(current_capital: float, reinvest_ratio: float, realized_profit: float) -> Dict[str, float]:
        ratio = max(0.0, min(1.0, float(reinvest_ratio)))
        reinvested = float(realized_profit) * ratio
        next_capital = float(current_capital) + reinvested
        return {
            "current_capital": float(current_capital),
            "reinvested": reinvested,
            "next_capital": next_capital,
        }
