from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class StateEvent:
  component: str
  state: str
  details: dict[str, Any] = field(default_factory=dict)
  created_at: str = field(default_factory=_utc_now_iso)


class StateManager:
  def __init__(self) -> None:
    self._lock = RLock()
    self._component_state: dict[str, str] = {}
    self._events: list[StateEvent] = []

  def set_state(self, component: str, state: str, details: dict[str, Any] | None = None) -> StateEvent:
    if not component.strip() or not state.strip():
      raise ValueError("Component and state are required.")
    event = StateEvent(component=component.strip(), state=state.strip(), details=dict(details or {}))
    with self._lock:
      self._component_state[event.component] = event.state
      self._events.append(event)
      return event

  def get_state(self, component: str) -> str:
    with self._lock:
      if component not in self._component_state:
        raise KeyError(f"Unknown component state: {component}")
      return self._component_state[component]

  def snapshot(self) -> dict[str, str]:
    with self._lock:
      return dict(self._component_state)

  def history(self, limit: int = 100) -> list[StateEvent]:
    with self._lock:
      return self._events[-limit:]
