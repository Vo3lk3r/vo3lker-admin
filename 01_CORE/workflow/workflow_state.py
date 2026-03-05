from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any

from workflow_definition import WorkflowDefinition


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class StepState:
  step_id: str
  status: str = "pending"
  attempts: int = 0
  started_at: str | None = None
  finished_at: str | None = None
  result: dict[str, Any] = field(default_factory=dict)
  error: str | None = None


class WorkflowState:
  def __init__(self, definition: WorkflowDefinition) -> None:
    self._lock = RLock()
    self.workflow_id = definition.workflow_id
    self.status = "pending"
    self.created_at = _utc_now_iso()
    self.updated_at = _utc_now_iso()
    self.steps: dict[str, StepState] = {step.step_id: StepState(step_id=step.step_id) for step in definition.steps}

  def mark_running(self, step_id: str) -> None:
    with self._lock:
      row = self.steps[step_id]
      row.status = "running"
      row.started_at = row.started_at or _utc_now_iso()
      row.attempts += 1
      self.status = "running"
      self.updated_at = _utc_now_iso()

  def mark_completed(self, step_id: str, result: dict[str, Any]) -> None:
    with self._lock:
      row = self.steps[step_id]
      row.status = "completed"
      row.result = dict(result)
      row.finished_at = _utc_now_iso()
      self.updated_at = _utc_now_iso()
      if all(x.status == "completed" for x in self.steps.values()):
        self.status = "completed"

  def mark_failed(self, step_id: str, error: str) -> None:
    with self._lock:
      row = self.steps[step_id]
      row.status = "failed"
      row.error = error
      row.finished_at = _utc_now_iso()
      self.status = "failed"
      self.updated_at = _utc_now_iso()

  def mark_retry(self, step_id: str) -> None:
    with self._lock:
      row = self.steps[step_id]
      row.status = "pending"
      row.error = None
      self.status = "running"
      self.updated_at = _utc_now_iso()

  def status_map(self) -> dict[str, str]:
    with self._lock:
      return {k: v.status for k, v in self.steps.items()}

  def to_dict(self) -> dict[str, Any]:
    with self._lock:
      return {
        "workflow_id": self.workflow_id,
        "status": self.status,
        "created_at": self.created_at,
        "updated_at": self.updated_at,
        "steps": {
          step_id: {
            "status": state.status,
            "attempts": state.attempts,
            "started_at": state.started_at,
            "finished_at": state.finished_at,
            "result": state.result,
            "error": state.error,
          }
          for step_id, state in self.steps.items()
        },
      }
