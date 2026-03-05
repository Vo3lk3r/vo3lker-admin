from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from risk_analyzer import RiskProfile
from scenario_analyzer import ScenarioImpact
from strategy_generator import StrategyCandidate


@dataclass(slots=True)
class StrategyEvaluation:
  strategy_id: str
  total_score: float
  impact_score: float
  risk_penalty: float
  cost_penalty: float
  metadata: dict[str, Any] = field(default_factory=dict)


class StrategyEvaluator:
  def evaluate_strategies(
    self,
    strategy: StrategyCandidate,
    risk: RiskProfile,
    scenarios: list[ScenarioImpact],
  ) -> StrategyEvaluation:
    if scenarios:
      avg_return = sum(x.projected_return for x in scenarios) / len(scenarios)
      avg_risk = sum(x.projected_risk for x in scenarios) / len(scenarios)
    else:
      avg_return = strategy.expected_impact
      avg_risk = risk.overall_risk

    impact_score = max(0.0, min(1.0, avg_return))
    risk_penalty = max(0.0, min(1.0, (0.6 * risk.overall_risk) + (0.4 * avg_risk)))
    cost_penalty = max(0.0, min(1.0, strategy.cost_estimate))
    total = max(0.0, min(1.0, (0.6 * impact_score) + (0.2 * (1.0 - risk_penalty)) + (0.2 * (1.0 - cost_penalty))))
    return StrategyEvaluation(
      strategy_id=strategy.strategy_id,
      total_score=round(total, 6),
      impact_score=round(impact_score, 6),
      risk_penalty=round(risk_penalty, 6),
      cost_penalty=round(cost_penalty, 6),
      metadata={"scenario_count": len(scenarios)},
    )

