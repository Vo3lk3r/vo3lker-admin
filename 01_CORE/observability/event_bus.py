from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class SystemEvent:
  event_type: str
  payload: dict[str, Any] = field(default_factory=dict)
  timestamp: str = field(default_factory=_utc_now_iso)


class EventBus:
  def __init__(self) -> None:
    self._lock = RLock()
    self._events: list[SystemEvent] = []

  def publish(self, event_type: str, payload: dict[str, Any] | None = None) -> SystemEvent:
    row = SystemEvent(event_type=event_type.strip(), payload=dict(payload or {}))
    with self._lock:
      self._events.append(row)
      return row

  def events(self, limit: int = 100) -> list[SystemEvent]:
    with self._lock:
      return self._events[-limit:]
