from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class EconomicSimulation:
  scenario: str
  projected_revenue: float
  projected_cost: float
  projected_profit: float
  projected_roi: float
  metadata: dict[str, Any] = field(default_factory=dict)


class EconomicSimulator:
  def simulate_economic_outcomes(self, base_revenue: float, base_cost: float) -> list[EconomicSimulation]:
    rows: list[EconomicSimulation] = []
    configs = [
      ("conservative", 0.95, 0.9),
      ("balanced", 1.05, 1.0),
      ("aggressive", 1.2, 1.15),
    ]
    for name, rev_mul, cost_mul in configs:
      revenue = base_revenue * rev_mul
      cost = base_cost * cost_mul
      profit = revenue - cost
      roi = 0.0 if cost <= 0 else profit / cost
      rows.append(
        EconomicSimulation(
          scenario=name,
          projected_revenue=round(revenue, 6),
          projected_cost=round(cost, 6),
          projected_profit=round(profit, 6),
          projected_roi=round(roi, 6),
        )
      )
    return rows
