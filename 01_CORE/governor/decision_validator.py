from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class DecisionValidation:
  valid: bool
  score: float
  reasons: list[str] = field(default_factory=list)
  metadata: dict[str, Any] = field(default_factory=dict)


class DecisionValidator:
  def validate_system_decisions(self, decision: dict[str, Any]) -> DecisionValidation:
    confidence = max(0.0, min(1.0, float(decision.get("confidence", 0.0))))
    risk = max(0.0, min(1.0, float(decision.get("risk", 0.0))))
    score = max(0.0, min(1.0, (0.7 * confidence) + (0.3 * (1.0 - risk))))
    reasons = []
    if confidence < 0.4:
      reasons.append("low_confidence")
    if risk > 0.8:
      reasons.append("high_risk")
    return DecisionValidation(valid=len(reasons) == 0, score=round(score, 6), reasons=reasons, metadata={"confidence": confidence, "risk": risk})
