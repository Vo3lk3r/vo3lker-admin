from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class AllocationPlan:
  budget_units: float
  allocations: dict[str, float] = field(default_factory=dict)
  metadata: dict[str, Any] = field(default_factory=dict)


class ResourceAllocator:
  def allocate_budget(self, budget_units: float, priorities: dict[str, float]) -> AllocationPlan:
    total_weight = sum(max(0.0, float(v)) for v in priorities.values())
    if total_weight <= 0:
      return AllocationPlan(budget_units=budget_units, allocations={k: 0.0 for k in priorities})
    allocations = {
      key: round((max(0.0, float(weight)) / total_weight) * budget_units, 6)
      for key, weight in priorities.items()
    }
    return AllocationPlan(budget_units=budget_units, allocations=allocations)
