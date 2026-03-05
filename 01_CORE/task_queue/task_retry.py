from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class RetryDecision:
  task_id: str
  action: str
  attempt: int
  reason: str
  time: str = field(default_factory=_utc_now_iso)


class TaskRetry:
  def __init__(self, max_retries: int = 2) -> None:
    if max_retries < 0:
      raise ValueError("max_retries must be non-negative.")
    self._lock = RLock()
    self._max_retries = max_retries
    self._attempts: dict[str, int] = {}

  def retry(self, task_id: str, reason: str) -> RetryDecision:
    with self._lock:
      attempt = self._attempts.get(task_id, 0) + 1
      self._attempts[task_id] = attempt
      action = "retry" if attempt <= self._max_retries else "abort"
      return RetryDecision(task_id=task_id, action=action, attempt=attempt, reason=reason)

  def attempts(self, task_id: str) -> int:
    with self._lock:
      return self._attempts.get(task_id, 0)
