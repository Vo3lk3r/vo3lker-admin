from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class RiskDecision:
  allowed: bool
  risk_score: float
  reasons: list[str] = field(default_factory=list)
  metadata: dict[str, Any] = field(default_factory=dict)


class RiskManager:
  def control_risks(self, strategy_confidence: float, opportunity_impact: float, autonomy_level: float) -> RiskDecision:
    risk = max(0.0, min(1.0, (opportunity_impact * 0.5) + ((1.0 - strategy_confidence) * 0.3) + (autonomy_level * 0.2)))
    allowed = risk <= 0.85
    reasons = [f"risk_score={risk:.3f}"]
    if not allowed:
      reasons.append("risk_too_high")
    return RiskDecision(allowed=allowed, risk_score=round(risk, 6), reasons=reasons, metadata={"strategy_confidence": strategy_confidence, "opportunity_impact": opportunity_impact, "autonomy_level": autonomy_level})
