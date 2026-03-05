from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class Evaluation:
  goal_id: str
  success_score: float
  risk_score: float
  efficiency_score: float
  overall_score: float
  metadata: dict[str, Any] = field(default_factory=dict)


class SelfEvaluator:
  def evaluate_results(self, goal_id: str, results: dict[str, Any]) -> Evaluation:
    completed = float(results.get("completed", 0))
    failed = float(results.get("failed", 0))
    total = max(1.0, completed + failed)
    success = completed / total
    risk = min(1.0, failed / total)
    efficiency = float(results.get("efficiency", 0.7))
    overall = max(0.0, min(1.0, (0.5 * success) + (0.3 * efficiency) + (0.2 * (1.0 - risk))))
    return Evaluation(
      goal_id=goal_id,
      success_score=round(success, 6),
      risk_score=round(risk, 6),
      efficiency_score=round(efficiency, 6),
      overall_score=round(overall, 6),
      metadata=dict(results),
    )
