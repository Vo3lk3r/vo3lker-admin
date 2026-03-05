from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any

from performance_analyzer import PerformanceReport


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class RewardRecord:
  task_id: str
  agent_id: str
  reward_score: float
  reward_units: int
  created_at: str = field(default_factory=_utc_now_iso)
  metadata: dict[str, Any] = field(default_factory=dict)


class RewardEngine:
  def __init__(self) -> None:
    self._lock = RLock()
    self._records: list[RewardRecord] = []

  def calculate_reward_score(self, report: PerformanceReport, feedback_rating: float | None = None) -> RewardRecord:
    bonus = 0.0 if feedback_rating is None else (max(0.0, min(1.0, feedback_rating)) * 0.2)
    score = max(0.0, min(1.0, report.overall_score + bonus))
    units = int(round(score * 100))
    row = RewardRecord(
      task_id=report.task_id,
      agent_id=report.agent_id,
      reward_score=round(score, 6),
      reward_units=units,
      metadata={"overall_score": report.overall_score, "feedback_rating": feedback_rating},
    )
    with self._lock:
      self._records.append(row)
      return row

  def history(self, limit: int = 100) -> list[RewardRecord]:
    with self._lock:
      return self._records[-limit:]
