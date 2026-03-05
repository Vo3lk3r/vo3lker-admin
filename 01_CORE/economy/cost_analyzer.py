from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from resource_tracker import ResourceSnapshot


@dataclass(slots=True)
class CostBreakdown:
  compute_cost: float
  memory_cost: float
  storage_cost: float
  api_cost: float
  total_cost: float
  metadata: dict[str, Any] = field(default_factory=dict)


class CostAnalyzer:
  def calculate_costs(self, resources: ResourceSnapshot, rates: dict[str, float] | None = None) -> CostBreakdown:
    r = dict(rates or {
      "cpu_hour": 0.12,
      "memory_gb_hour": 0.03,
      "storage_gb": 0.005,
      "api_call": 0.0002,
    })
    compute = resources.cpu_hours * float(r.get("cpu_hour", 0.12))
    memory = resources.memory_gb_hours * float(r.get("memory_gb_hour", 0.03))
    storage = resources.storage_gb * float(r.get("storage_gb", 0.005))
    api = resources.api_calls * float(r.get("api_call", 0.0002))
    total = compute + memory + storage + api
    return CostBreakdown(
      compute_cost=round(compute, 6),
      memory_cost=round(memory, 6),
      storage_cost=round(storage, 6),
      api_cost=round(api, 6),
      total_cost=round(total, 6),
      metadata={"rates": r},
    )
