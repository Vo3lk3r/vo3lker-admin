from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from decision_engine import DecisionEngine
from environment_model import EnvironmentEngine
from prediction_engine import PredictionEngine
from reality_feedback import RealityFeedback
from scenario_generator import ScenarioGenerator
from simulation_engine import SimulationEngine
from state_engine import StateEngine
from strategy_evaluator import StrategyEvaluator


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


class WorldModelEngine:
  def __init__(self, root: str | Path) -> None:
    self.root = Path(root).resolve()
    self.log_path = self.root / "01_CORE" / "world_model" / "world_model.log"
    self.environment = EnvironmentEngine()
    self.state = StateEngine()
    self.predictor = PredictionEngine()
    self.scenarios = ScenarioGenerator()
    self.simulator = SimulationEngine(self.predictor)
    self.strategy_evaluator = StrategyEvaluator()
    self.decision = DecisionEngine()
    self.feedback = RealityFeedback()

  def run_cycle(self, state_id: str, signals: dict[str, Any], strategy_id: str = "strategy-default") -> dict[str, Any]:
    env = self.environment.model_environment(signals)
    world_state = self.state.track_system_state(state_id, {"signals": signals, "factors": env.factors})
    scenarios = self.scenarios.generate_future_scenarios(env.factors)
    simulations = self.simulator.simulate_scenarios(scenarios)
    strategy = self.strategy_evaluator.evaluate_strategies(strategy_id, simulations)
    decision = self.decision.choose_optimal_decisions(simulations)

    payload = {
      "environment": asdict(env),
      "state": asdict(world_state),
      "scenarios": [asdict(x) for x in scenarios],
      "simulations": simulations,
      "strategy": asdict(strategy),
      "decision": asdict(decision),
    }
    self._log("cycle", {"state_id": state_id, "strategy_id": strategy_id, "scenario_count": len(scenarios), "decision": decision.selected_scenario_id})
    return payload

  def compare_predictions_with_real_results(self, scenario_id: str, predicted_outcome: float, actual_outcome: float) -> dict[str, Any]:
    row = self.feedback.compare_predictions_with_real_results(scenario_id, predicted_outcome, actual_outcome)
    self._log("reality_feedback", {"scenario_id": scenario_id, "drift": row.drift})
    return asdict(row)

  def _log(self, event: str, payload: dict[str, Any]) -> None:
    self.log_path.parent.mkdir(parents=True, exist_ok=True)
    self.log_path.touch(exist_ok=True)
    with self.log_path.open("a", encoding="utf-8") as fp:
      fp.write(json.dumps({"time": _utc_now_iso(), "event": event, "payload": payload}, ensure_ascii=True) + "\n")


def main() -> int:
  root = Path(__file__).resolve().parents[2]
  engine = WorldModelEngine(root)
  out = engine.run_cycle(
    state_id="world-state-1",
    signals={"backlog": 12, "error_rate": 0.08, "utilization": 0.7},
    strategy_id="strategy-core",
  )
  selected = out["decision"]["selected_scenario_id"]
  pred = next((x["prediction"]["outcome_score"] for x in out["simulations"] if x["scenario"]["scenario_id"] == selected), 0.0)
  fb = engine.compare_predictions_with_real_results(selected, float(pred), 0.74)
  print({"decision": selected, "drift": fb["drift"]})
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
