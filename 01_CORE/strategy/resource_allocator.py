from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from strategy_generator import StrategyCandidate


@dataclass(slots=True)
class ResourcePlan:
  strategy_id: str
  cpu_units: int
  budget_units: int
  team_slots: int
  metadata: dict[str, Any] = field(default_factory=dict)


class ResourceAllocator:
  def allocate_resources(self, strategy: StrategyCandidate, max_cpu: int = 10, max_budget: int = 100, max_team_slots: int = 10) -> ResourcePlan:
    cpu = max(1, min(max_cpu, int(round(strategy.cost_estimate * max_cpu))))
    budget = max(1, min(max_budget, int(round(strategy.cost_estimate * max_budget))))
    team = max(1, min(max_team_slots, int(round(strategy.cost_estimate * max_team_slots))))
    return ResourcePlan(
      strategy_id=strategy.strategy_id,
      cpu_units=cpu,
      budget_units=budget,
      team_slots=team,
      metadata={"cost_estimate": strategy.cost_estimate},
    )

