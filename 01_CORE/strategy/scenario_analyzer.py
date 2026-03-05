from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from market_analyzer import MarketSnapshot
from strategy_generator import StrategyCandidate


@dataclass(slots=True)
class ScenarioImpact:
  strategy_id: str
  scenario: str
  projected_return: float
  projected_risk: float
  metadata: dict[str, Any] = field(default_factory=dict)


class ScenarioAnalyzer:
  def analyze_scenarios(self, strategy: StrategyCandidate, market: MarketSnapshot) -> list[ScenarioImpact]:
    base_return = strategy.expected_impact
    base_risk = market.volatility_score
    return [
      ScenarioImpact(
        strategy_id=strategy.strategy_id,
        scenario="base",
        projected_return=round(base_return, 6),
        projected_risk=round(base_risk, 6),
      ),
      ScenarioImpact(
        strategy_id=strategy.strategy_id,
        scenario="upside",
        projected_return=round(min(1.0, base_return * 1.15), 6),
        projected_risk=round(max(0.0, base_risk * 0.9), 6),
      ),
      ScenarioImpact(
        strategy_id=strategy.strategy_id,
        scenario="downside",
        projected_return=round(max(0.0, base_return * 0.75), 6),
        projected_risk=round(min(1.0, base_risk * 1.2), 6),
      ),
    ]

