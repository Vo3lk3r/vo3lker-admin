from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class RuntimeEvent:
  component: str
  state: str
  metadata: dict[str, Any] = field(default_factory=dict)
  time: str = field(default_factory=_utc_now_iso)


class StateManager:
  def __init__(self) -> None:
    self._lock = RLock()
    self._state: dict[str, str] = {}
    self._events: list[RuntimeEvent] = []

  def set_state(self, component: str, state: str, metadata: dict[str, Any] | None = None) -> RuntimeEvent:
    event = RuntimeEvent(component=component.strip(), state=state.strip(), metadata=dict(metadata or {}))
    with self._lock:
      self._state[event.component] = event.state
      self._events.append(event)
      return event

  def get_state(self, component: str) -> str | None:
    with self._lock:
      return self._state.get(component)

  def snapshot(self) -> dict[str, str]:
    with self._lock:
      return dict(self._state)

  def history(self, limit: int = 200) -> list[RuntimeEvent]:
    with self._lock:
      return self._events[-limit:]
