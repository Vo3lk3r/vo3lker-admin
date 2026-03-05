from __future__ import annotations

from dataclasses import dataclass

from strategy_evaluator import StrategyEvaluation
from strategy_generator import StrategyCandidate


@dataclass(slots=True)
class SelectionDecision:
  strategy_id: str
  score: float
  rationale: str


class StrategySelector:
  def select_optimal_strategy(
    self,
    strategies: list[StrategyCandidate],
    evaluations: list[StrategyEvaluation],
  ) -> SelectionDecision:
    if not strategies or not evaluations:
      raise ValueError("Strategies and evaluations are required.")
    eval_map = {x.strategy_id: x for x in evaluations}
    ranked = [
      (eval_map[s.strategy_id].total_score, s)
      for s in strategies
      if s.strategy_id in eval_map
    ]
    if not ranked:
      raise ValueError("No matching strategy evaluations.")
    ranked.sort(key=lambda x: x[0], reverse=True)
    score, chosen = ranked[0]
    return SelectionDecision(
      strategy_id=chosen.strategy_id,
      score=round(score, 6),
      rationale="highest_total_score",
    )

