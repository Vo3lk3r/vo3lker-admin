from __future__ import annotations

from model_registry import ModelSpec


class LatencyManager:
  def prioritize_latency(self, models: list[ModelSpec], max_latency_ms: float | None = None) -> list[ModelSpec]:
    rows = sorted(models, key=lambda x: x.avg_latency_ms)
    if max_latency_ms is None:
      return rows
    return [x for x in rows if x.avg_latency_ms <= max_latency_ms]
