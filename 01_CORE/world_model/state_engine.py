from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class WorldState:
  state_id: str
  variables: dict[str, Any] = field(default_factory=dict)
  updated_at: str = field(default_factory=_utc_now_iso)


class StateEngine:
  def __init__(self) -> None:
    self._lock = RLock()
    self._states: dict[str, WorldState] = {}

  def track_system_state(self, state_id: str, updates: dict[str, Any]) -> WorldState:
    with self._lock:
      row = self._states.get(state_id)
      if row is None:
        row = WorldState(state_id=state_id)
        self._states[state_id] = row
      row.variables.update(dict(updates))
      row.updated_at = _utc_now_iso()
      return row

  def get_state(self, state_id: str) -> WorldState | None:
    with self._lock:
      return self._states.get(state_id)
