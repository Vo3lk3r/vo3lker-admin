from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from goal_manager import GoalManager
from long_term_planner import LongTermPlanner
from market_analyzer import MarketAnalyzer
from resource_allocator import ResourceAllocator
from risk_analyzer import RiskAnalyzer
from scenario_analyzer import ScenarioAnalyzer
from strategy_evaluator import StrategyEvaluation, StrategyEvaluator
from strategy_generator import StrategyGenerator
from strategy_selector import StrategySelector


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


class StrategyEngine:
  def __init__(self, root: str | Path) -> None:
    self.root = Path(root).resolve()
    self.log_path = self.root / "01_CORE" / "strategy" / "strategy.log"
    self.goal_manager = GoalManager()
    self.generator = StrategyGenerator()
    self.scenario_analyzer = ScenarioAnalyzer()
    self.evaluator = StrategyEvaluator()
    self.selector = StrategySelector()
    self.long_term = LongTermPlanner()
    self.resource_allocator = ResourceAllocator()
    self.market = MarketAnalyzer()
    self.risk = RiskAnalyzer()

  def generate_strategies(self, goal_title: str, market_signals: dict[str, Any]) -> dict[str, Any]:
    goal = self.goal_manager.manage_long_term_goals(goal_title, horizon="12m", priority=7)
    market_snapshot = self.market.analyze_market_data(market_signals)
    risk_profile = self.risk.analyze_risk(market_snapshot)
    candidates = self.generator.generate_strategies(goal, market_snapshot)

    evals: list[StrategyEvaluation] = []
    scenario_map: dict[str, list[dict[str, Any]]] = {}
    resource_map: dict[str, dict[str, Any]] = {}
    for row in candidates:
      scenarios = self.scenario_analyzer.analyze_scenarios(row, market_snapshot)
      scenario_map[row.strategy_id] = [asdict(x) for x in scenarios]
      eval_report = self.evaluator.evaluate_strategies(row, risk_profile, scenarios)
      evals.append(eval_report)
      resource_map[row.strategy_id] = asdict(self.resource_allocator.allocate_resources(row))

    decision = self.selector.select_optimal_strategy(candidates, evals)
    plan = self.long_term.build_long_term_plan(goal)

    payload = {
      "goal": asdict(goal),
      "market": asdict(market_snapshot),
      "risk": asdict(risk_profile),
      "strategies": [asdict(x) for x in candidates],
      "scenarios": scenario_map,
      "evaluations": [asdict(x) for x in evals],
      "selection": asdict(decision),
      "resources": resource_map,
      "long_term_plan": asdict(plan),
    }
    self._log("generate_strategies", {"goal_id": goal.goal_id, "selected_strategy": decision.strategy_id})
    return payload

  def optimize_strategy_based_on_results(
    self,
    evaluation: StrategyEvaluation,
    actual_outcome: float,
    actual_cost: float,
    actual_risk: float,
  ) -> dict[str, Any]:
    expected_score = evaluation.total_score
    outcome = max(0.0, min(1.0, actual_outcome))
    cost = max(0.0, min(1.0, actual_cost))
    risk = max(0.0, min(1.0, actual_risk))
    realized = max(0.0, min(1.0, (0.6 * outcome) + (0.2 * (1.0 - cost)) + (0.2 * (1.0 - risk))))
    drift = round(realized - expected_score, 6)
    recommendation = "keep_strategy"
    if drift < -0.1:
      recommendation = "reduce_cost_and_risk"
    elif drift > 0.1:
      recommendation = "scale_strategy"
    payload = {
      "strategy_id": evaluation.strategy_id,
      "expected_score": expected_score,
      "realized_score": round(realized, 6),
      "drift": drift,
      "recommendation": recommendation,
    }
    self._log("optimize_strategy", payload)
    return payload

  def _log(self, event: str, payload: dict[str, Any]) -> None:
    self.log_path.parent.mkdir(parents=True, exist_ok=True)
    self.log_path.touch(exist_ok=True)
    with self.log_path.open("a", encoding="utf-8") as fp:
      fp.write(json.dumps({"time": _utc_now_iso(), "event": event, "payload": payload}, ensure_ascii=True) + "\n")


def main() -> int:
  root = Path(__file__).resolve().parents[2]
  engine = StrategyEngine(root)
  run = engine.generate_strategies(
    goal_title="Expand VO3LK3R strategic capabilities",
    market_signals={"demand": 0.8, "competition": 0.6, "growth": 0.75, "volatility": 0.35},
  )
  selected_id = run["selection"]["strategy_id"]
  selected_eval = next(x for x in run["evaluations"] if x["strategy_id"] == selected_id)
  optimization = engine.optimize_strategy_based_on_results(
    evaluation=StrategyEvaluation(**selected_eval),
    actual_outcome=0.78,
    actual_cost=0.42,
    actual_risk=0.3,
  )
  print({"selected": selected_id, "recommendation": optimization["recommendation"]})
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
