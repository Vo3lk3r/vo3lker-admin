from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class RecoveryDecision:
  task_id: str
  action: str
  attempts: int
  reason: str
  created_at: str = field(default_factory=_utc_now_iso)


class ErrorRecovery:
  def __init__(self, max_retries: int = 2) -> None:
    if max_retries < 0:
      raise ValueError("max_retries must be non-negative.")
    self._lock = RLock()
    self._max_retries = max_retries
    self._attempts: dict[str, int] = {}
    self._history: list[RecoveryDecision] = []

  def on_failure(self, task_id: str, reason: str) -> RecoveryDecision:
    with self._lock:
      attempts = self._attempts.get(task_id, 0) + 1
      self._attempts[task_id] = attempts
      action = "retry" if attempts <= self._max_retries else "abort"
      decision = RecoveryDecision(task_id=task_id, action=action, attempts=attempts, reason=reason)
      self._history.append(decision)
      return decision

  def attempts(self, task_id: str) -> int:
    with self._lock:
      return self._attempts.get(task_id, 0)

  def history(self, limit: int = 100) -> list[RecoveryDecision]:
    with self._lock:
      return self._history[-limit:]
