from __future__ import annotations

from model_registry import ModelSpec


class RoutingEngine:
  def select_model(self, task_type: str, models: list[ModelSpec]) -> ModelSpec:
    if not models:
      raise RuntimeError("No candidate models available.")
    filtered = [m for m in models if task_type in m.capabilities or "general" in m.capabilities]
    if not filtered:
      filtered = models
    # weighted routing: quality first, then cost, then latency
    filtered.sort(key=lambda m: (m.quality_score, -m.cost_per_1k_tokens, -m.avg_latency_ms), reverse=True)
    return filtered[0]
