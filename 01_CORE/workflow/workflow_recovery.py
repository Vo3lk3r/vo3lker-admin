from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class RecoveryAction:
  workflow_id: str
  step_id: str
  action: str
  attempt: int
  reason: str
  time: str = field(default_factory=_utc_now_iso)


class WorkflowRecovery:
  def __init__(self) -> None:
    self._lock = RLock()
    self._history: list[RecoveryAction] = []

  def handle_error(self, workflow_id: str, step_id: str, attempt: int, retry_limit: int, reason: str) -> RecoveryAction:
    action = "retry" if attempt <= retry_limit else "fail"
    row = RecoveryAction(
      workflow_id=workflow_id,
      step_id=step_id,
      action=action,
      attempt=attempt,
      reason=reason,
    )
    with self._lock:
      self._history.append(row)
      return row

  def history(self, limit: int = 100) -> list[RecoveryAction]:
    with self._lock:
      return self._history[-limit:]
