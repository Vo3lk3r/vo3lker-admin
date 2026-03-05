from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from market_analyzer import MarketSnapshot


@dataclass(slots=True)
class RiskProfile:
  overall_risk: float
  execution_risk: float
  market_risk: float
  compliance_risk: float
  metadata: dict[str, Any] = field(default_factory=dict)


class RiskAnalyzer:
  def analyze_risk(self, market: MarketSnapshot, execution_signal: float = 0.4, compliance_signal: float = 0.2) -> RiskProfile:
    execution = max(0.0, min(1.0, execution_signal))
    compliance = max(0.0, min(1.0, compliance_signal))
    market_risk = max(0.0, min(1.0, (0.4 * market.volatility_score) + (0.3 * market.competition_score) + (0.3 * (1.0 - market.growth_score))))
    overall = max(0.0, min(1.0, (0.4 * market_risk) + (0.35 * execution) + (0.25 * compliance)))
    return RiskProfile(
      overall_risk=round(overall, 6),
      execution_risk=round(execution, 6),
      market_risk=round(market_risk, 6),
      compliance_risk=round(compliance, 6),
      metadata={},
    )

