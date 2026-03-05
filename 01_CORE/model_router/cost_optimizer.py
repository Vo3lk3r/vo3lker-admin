from __future__ import annotations

from model_registry import ModelSpec


class CostOptimizer:
  def optimize_cost(self, models: list[ModelSpec], max_cost: float | None = None) -> list[ModelSpec]:
    rows = sorted(models, key=lambda x: x.cost_per_1k_tokens)
    if max_cost is None:
      return rows
    return [x for x in rows if x.cost_per_1k_tokens <= max_cost]
