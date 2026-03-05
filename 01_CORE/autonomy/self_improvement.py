from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class ImprovementUpdate:
  strategy_id: str
  autonomy_level: float
  adjustments: dict[str, Any] = field(default_factory=dict)
  updated_at: str = field(default_factory=_utc_now_iso)


class SelfImprovement:
  def __init__(self) -> None:
    self._lock = RLock()
    self._updates: list[ImprovementUpdate] = []

  def improve_strategies(self, strategy_id: str, evaluation_score: float, current_autonomy: float) -> ImprovementUpdate:
    delta = 0.05 if evaluation_score >= 0.75 else (-0.05 if evaluation_score < 0.5 else 0.0)
    new_autonomy = max(0.0, min(1.0, current_autonomy + delta))
    row = ImprovementUpdate(
      strategy_id=strategy_id,
      autonomy_level=round(new_autonomy, 6),
      adjustments={"evaluation_score": evaluation_score, "delta": delta},
    )
    with self._lock:
      self._updates.append(row)
      return row

  def history(self, limit: int = 100) -> list[ImprovementUpdate]:
    with self._lock:
      return self._updates[-limit:]
