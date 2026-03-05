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
  reason: str
  attempts: int
  rerouted_to: str | None = None
  created_at: str = field(default_factory=_utc_now_iso)


class RecoveryEngine:
  def __init__(self, max_retries: int = 2) -> None:
    if max_retries < 0:
      raise ValueError("max_retries must be non-negative.")
    self._lock = RLock()
    self._max_retries = max_retries
    self._attempts: dict[str, int] = {}
    self._events: list[RecoveryEvent] = []

  def handle_failure(
    self,
    task_id: str,
    error: str,
    reroute_agent_id: str | None = None,
  ) -> RecoveryEvent:
    if not task_id.strip():
      raise ValueError("Task id is required.")

    with self._lock:
      attempts = self._attempts.get(task_id, 0) + 1
      self._attempts[task_id] = attempts

      if attempts <= self._max_retries:
        event = RecoveryEvent(
          task_id=task_id,
          action="retry",
          reason=error,
          attempts=attempts,
        )
      elif reroute_agent_id:
        event = RecoveryEvent(
          task_id=task_id,
          action="reroute",
          reason=error,
          attempts=attempts,
          rerouted_to=reroute_agent_id,
        )
      else:
        event = RecoveryEvent(
          task_id=task_id,
          action="abort",
          reason=error,
          attempts=attempts,
        )

      self._events.append(event)
      return event

  def attempts_for_task(self, task_id: str) -> int:
    with self._lock:
      return self._attempts.get(task_id, 0)

  def history(self, limit: int = 100) -> list[RecoveryEvent]:
    with self._lock:
      return self._events[-limit:]
