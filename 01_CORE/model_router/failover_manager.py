from __future__ import annotations

from model_registry import ModelSpec


class FailoverManager:
  def handle_failover(self, current_model_id: str, candidates: list[ModelSpec]) -> ModelSpec | None:
    for spec in candidates:
      if spec.model_id != current_model_id and spec.available:
        return spec
    return None
