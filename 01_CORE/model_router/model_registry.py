from __future__ import annotations

from dataclasses import dataclass, field
from threading import RLock


@dataclass(slots=True)
class ModelSpec:
  model_id: str
  provider: str
  capabilities: set[str] = field(default_factory=set)
  cost_per_1k_tokens: float = 0.0
  avg_latency_ms: float = 1000.0
  quality_score: float = 0.8
  available: bool = True


class ModelRegistry:
  def __init__(self) -> None:
    self._lock = RLock()
    self._models: dict[str, ModelSpec] = {}

  def register_model(self, spec: ModelSpec) -> None:
    with self._lock:
      self._models[spec.model_id] = spec

  def list_models(self) -> list[ModelSpec]:
    with self._lock:
      return list(self._models.values())

  def available_models(self) -> list[ModelSpec]:
    with self._lock:
      return [x for x in self._models.values() if x.available]

  def set_availability(self, model_id: str, available: bool) -> None:
    with self._lock:
      spec = self._models.get(model_id)
      if spec is None:
        raise KeyError(f"Unknown model: {model_id}")
      spec.available = available
