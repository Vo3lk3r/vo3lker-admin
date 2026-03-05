from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class RecoveryEvent:
  task_id: str
  action: str
  attempt: int
  reason: str
  time: str = field(default_factory=_utc_now_iso)


class ErrorRecovery:
  def __init__(self, max_retries: int = 2) -> None:
    self._lock = RLock()
    self._max_retries = max_retries
    self._attempts: dict[str, int] = {}
    self._events: list[RecoveryEvent] = []

  def handle_failure(self, task_id: str, reason: str) -> RecoveryEvent:
    with self._lock:
      attempt = self._attempts.get(task_id, 0) + 1
      self._attempts[task_id] = attempt
      action = "retry" if attempt <= self._max_retries else "abort"
      event = RecoveryEvent(task_id=task_id, action=action, attempt=attempt, reason=reason)
      self._events.append(event)
      return event

  def history(self, limit: int = 100) -> list[RecoveryEvent]:
    with self._lock:
      return self._events[-limit:]
