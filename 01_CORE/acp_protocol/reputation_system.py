from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class ReputationRecord:
  agent_id: str
  score: float = 0.5
  completed_tasks: int = 0
  failed_tasks: int = 0
  policy_violations: int = 0
  last_updated: str = field(default_factory=_utc_now_iso)


class ReputationSystem:
  def __init__(self) -> None:
    self._lock = RLock()
    self._records: dict[str, ReputationRecord] = {}

  def _get_or_create(self, agent_id: str) -> ReputationRecord:
    record = self._records.get(agent_id)
    if record is None:
      record = ReputationRecord(agent_id=agent_id)
      self._records[agent_id] = record
    return record

  def record_task_outcome(self, agent_id: str, success: bool) -> ReputationRecord:
    with self._lock:
      record = self._get_or_create(agent_id)
      if success:
        record.completed_tasks += 1
      else:
        record.failed_tasks += 1
      self._recompute(record)
      return record

  def apply_policy_violation(self, agent_id: str, severity: float = 1.0) -> ReputationRecord:
    if severity <= 0:
      raise ValueError("Severity must be greater than zero.")
    with self._lock:
      record = self._get_or_create(agent_id)
      record.policy_violations += int(round(severity))
      self._recompute(record, violation_boost=0.02 * severity)
      return record

  def get_score(self, agent_id: str) -> float:
    with self._lock:
      return self._get_or_create(agent_id).score

  def rank_agents(self) -> list[ReputationRecord]:
    with self._lock:
      return sorted(self._records.values(), key=lambda r: r.score, reverse=True)

  def _recompute(self, record: ReputationRecord, violation_boost: float = 0.0) -> None:
    total_tasks = record.completed_tasks + record.failed_tasks
    if total_tasks == 0:
      success_rate = 0.5
    else:
      success_rate = record.completed_tasks / total_tasks
    penalty = (record.policy_violations * 0.05) + violation_boost
    record.score = max(0.0, min(1.0, (0.2 + (0.8 * success_rate)) - penalty))
    record.last_updated = _utc_now_iso()
