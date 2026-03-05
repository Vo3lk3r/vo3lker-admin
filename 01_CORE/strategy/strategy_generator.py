from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

from goal_manager import StrategicGoal
from market_analyzer import MarketSnapshot


@dataclass(slots=True)
class StrategyCandidate:
  strategy_id: str
  goal_id: str
  name: str
  actions: list[str] = field(default_factory=list)
  expected_impact: float = 0.0
  cost_estimate: float = 0.0
  metadata: dict[str, Any] = field(default_factory=dict)


class StrategyGenerator:
  def generate_strategies(self, goal: StrategicGoal, market: MarketSnapshot) -> list[StrategyCandidate]:
    base = goal.title
    return [
      StrategyCandidate(
        strategy_id=f"strat-{uuid4()}",
        goal_id=goal.goal_id,
        name=f"{base} - Balanced",
        actions=["stabilize_core", "incremental_scale", "measure_kpis"],
        expected_impact=round((0.5 * market.demand_score) + (0.3 * market.growth_score) + 0.2, 6),
        cost_estimate=0.45,
      ),
      StrategyCandidate(
        strategy_id=f"strat-{uuid4()}",
        goal_id=goal.goal_id,
        name=f"{base} - Aggressive",
        actions=["rapid_expand", "heavy_automation", "market_capture"],
        expected_impact=round((0.6 * market.demand_score) + (0.4 * market.growth_score), 6),
        cost_estimate=0.8,
      ),
      StrategyCandidate(
        strategy_id=f"strat-{uuid4()}",
        goal_id=goal.goal_id,
        name=f"{base} - Defensive",
        actions=["risk_hardening", "quality_controls", "cost_reduction"],
        expected_impact=round((0.4 * market.demand_score) + (0.4 * (1.0 - market.volatility_score)) + 0.1, 6),
        cost_estimate=0.3,
      ),
    ]

