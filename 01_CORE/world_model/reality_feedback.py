from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class FeedbackRecord:
  scenario_id: str
  predicted_outcome: float
  actual_outcome: float
  drift: float
  created_at: str = field(default_factory=_utc_now_iso)
  metadata: dict[str, Any] = field(default_factory=dict)


class RealityFeedback:
  def __init__(self) -> None:
    self._lock = RLock()
    self._records: list[FeedbackRecord] = []

  def compare_predictions_with_real_results(self, scenario_id: str, predicted_outcome: float, actual_outcome: float, metadata: dict[str, Any] | None = None) -> FeedbackRecord:
    drift = abs(float(predicted_outcome) - float(actual_outcome))
    row = FeedbackRecord(
      scenario_id=scenario_id,
      predicted_outcome=float(predicted_outcome),
      actual_outcome=float(actual_outcome),
      drift=round(drift, 6),
      metadata=dict(metadata or {}),
    )
    with self._lock:
      self._records.append(row)
      return row

  def history(self, limit: int = 100) -> list[FeedbackRecord]:
    with self._lock:
      return self._records[-limit:]
