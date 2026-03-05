from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class StrategyState:
  agent_id: str
  strategy_version: int = 1
  parameters: dict[str, Any] = field(default_factory=dict)
  updated_at: str = field(default_factory=_utc_now_iso)


class StrategyUpdater:
  def __init__(self) -> None:
    self._lock = RLock()
    self._states: dict[str, StrategyState] = {}

  def update_strategies(self, agent_id: str, signal_score: float, adjustments: dict[str, Any] | None = None) -> StrategyState:
    if not agent_id.strip():
      raise ValueError("agent_id is required.")
    with self._lock:
      state = self._states.get(agent_id)
      if state is None:
        state = StrategyState(agent_id=agent_id, parameters={"exploration": 0.2, "confidence": 0.5})
        self._states[agent_id] = state
      state.strategy_version += 1
      state.parameters["confidence"] = round(max(0.0, min(1.0, signal_score)), 6)
      if adjustments:
        state.parameters.update(dict(adjustments))
      state.updated_at = _utc_now_iso()
      return state

  def get_strategy(self, agent_id: str) -> StrategyState | None:
    with self._lock:
      return self._states.get(agent_id)
