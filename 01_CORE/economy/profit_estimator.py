from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class ProfitEstimate:
  revenue: float
  cost: float
  profit: float
  margin: float
  metadata: dict[str, Any] = field(default_factory=dict)


class ProfitEstimator:
  def estimate_profits(self, revenue_inputs: dict[str, float], total_cost: float) -> ProfitEstimate:
    revenue = float(revenue_inputs.get("base_revenue", 0.0)) + float(revenue_inputs.get("growth_revenue", 0.0))
    cost = float(total_cost)
    profit = revenue - cost
    margin = 0.0 if revenue <= 0 else profit / revenue
    return ProfitEstimate(
      revenue=round(revenue, 6),
      cost=round(cost, 6),
      profit=round(profit, 6),
      margin=round(margin, 6),
      metadata={"inputs": dict(revenue_inputs)},
    )
