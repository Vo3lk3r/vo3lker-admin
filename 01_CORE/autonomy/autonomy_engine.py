from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agent_coordinator import AgentCoordinator
from autonomy_policy import AutonomyPolicy
from goal_engine import GoalEngine
from initiative_manager import InitiativeManager
from opportunity_scanner import OpportunityScanner
from risk_manager import RiskManager
from self_evaluator import SelfEvaluator
from self_improvement import SelfImprovement
from strategy_engine import StrategyEngine


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


class AutonomyEngine:
  def __init__(self, root: str | Path) -> None:
    self.root = Path(root).resolve()
    self.log_path = self.root / "01_CORE" / "autonomy" / "autonomy.log"
    self.goal_engine = GoalEngine()
    self.scanner = OpportunityScanner()
    self.strategy_engine = StrategyEngine()
    self.initiative_manager = InitiativeManager()
    self.coordinator = AgentCoordinator()
    self.evaluator = SelfEvaluator()
    self.improvement = SelfImprovement()
    self.risk = RiskManager()
    self.policy = AutonomyPolicy()

  def run_cycle(self, mission: str, signals: dict[str, Any], agents: list[dict[str, Any]]) -> dict[str, Any]:
    goals = self.goal_engine.generate_goals(mission, context={"signals": signals})
    opportunities = self.scanner.scan_opportunities(signals)
    primary_goal = goals[0]
    strategy = self.strategy_engine.create_strategies(
      goal_id=primary_goal.goal_id,
      objective=primary_goal.objective,
      opportunities=[asdict(x) for x in opportunities],
    )

    risk_decision = self.risk.control_risks(
      strategy_confidence=strategy.confidence,
      opportunity_impact=max(x.impact for x in opportunities),
      autonomy_level=self.policy.state().autonomy_level,
    )
    policy = self.policy.enforce(risk_decision.risk_score)
    if policy.blocked or not risk_decision.allowed:
      payload = {
        "ok": False,
        "status": "blocked",
        "goal": asdict(primary_goal),
        "strategy": asdict(strategy),
        "risk": asdict(risk_decision),
        "policy": asdict(policy),
      }
      self._log("cycle_blocked", {"goal_id": primary_goal.goal_id, "risk_score": risk_decision.risk_score})
      return payload

    initiative = self.initiative_manager.launch_workflows(
      goal_id=primary_goal.goal_id,
      strategy_id=strategy.strategy_id,
      steps=strategy.steps,
      metadata={"confidence": strategy.confidence},
    )
    coordination = self.coordinator.coordinate_agents(
      initiative_id=initiative.initiative_id,
      available_agents=agents,
      workflow_steps=initiative.workflow,
    )

    simulated_results = {
      "completed": float(len(coordination.assignments)),
      "failed": 0.0 if coordination.assignments else 1.0,
      "efficiency": 0.75 if coordination.assignments else 0.2,
    }
    evaluation = self.evaluator.evaluate_results(primary_goal.goal_id, simulated_results)
    improvement = self.improvement.improve_strategies(
      strategy_id=strategy.strategy_id,
      evaluation_score=evaluation.overall_score,
      current_autonomy=self.policy.state().autonomy_level,
    )
    self.policy.manage_autonomy_level(improvement.autonomy_level)

    payload = {
      "ok": True,
      "status": "executed",
      "goal": asdict(primary_goal),
      "opportunities": [asdict(x) for x in opportunities],
      "strategy": asdict(strategy),
      "initiative": asdict(initiative),
      "coordination": asdict(coordination),
      "evaluation": asdict(evaluation),
      "improvement": asdict(improvement),
      "policy": asdict(self.policy.state()),
      "risk": asdict(risk_decision),
    }
    self._log("cycle_executed", {"goal_id": primary_goal.goal_id, "initiative_id": initiative.initiative_id, "overall_score": evaluation.overall_score})
    return payload

  def _log(self, event: str, payload: dict[str, Any]) -> None:
    self.log_path.parent.mkdir(parents=True, exist_ok=True)
    self.log_path.touch(exist_ok=True)
    with self.log_path.open("a", encoding="utf-8") as fp:
      fp.write(json.dumps({"time": _utc_now_iso(), "event": event, "payload": payload}, ensure_ascii=True) + "\n")


def main() -> int:
  root = Path(__file__).resolve().parents[2]
  engine = AutonomyEngine(root)
  out = engine.run_cycle(
    mission="Advance VO3LK3R autonomy",
    signals={"backlog": 12, "error_rate": 0.04, "utilization": 0.55},
    agents=[{"agent_id": "agent-alpha"}, {"agent_id": "agent-beta"}],
  )
  print({"ok": out["ok"], "status": out["status"], "goal": out["goal"]["goal_id"]})
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
