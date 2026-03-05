from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class StrategyScore:
  strategy_id: str
  score: float
  expected_outcome: float
  expected_risk: float
  metadata: dict[str, Any] = field(default_factory=dict)


class StrategyEvaluator:
  def evaluate_strategies(self, strategy_id: str, simulation_rows: list[dict[str, Any]]) -> StrategyScore:
    if not simulation_rows:
      return StrategyScore(strategy_id=strategy_id, score=0.0, expected_outcome=0.0, expected_risk=1.0)
    outcomes = [float(x["prediction"].get("outcome_score", 0.0)) for x in simulation_rows]
    risks = [float(x["prediction"].get("risk_score", 1.0)) for x in simulation_rows]
    avg_outcome = sum(outcomes) / len(outcomes)
    avg_risk = sum(risks) / len(risks)
    score = max(0.0, min(1.0, (0.7 * avg_outcome) + (0.3 * (1.0 - avg_risk))))
    return StrategyScore(
      strategy_id=strategy_id,
      score=round(score, 6),
      expected_outcome=round(avg_outcome, 6),
      expected_risk=round(avg_risk, 6),
      metadata={"simulations": len(simulation_rows)},
    )
