from __future__ import annotations


class ProfitCalculator:
    @staticmethod
    def calculate_profit(revenue: float, costs: float) -> float:
        return float(revenue) - float(costs)

    @staticmethod
    def profit_margin(revenue: float, profit: float) -> float:
        if revenue <= 0:
            return 0.0
        return float(profit / revenue)
