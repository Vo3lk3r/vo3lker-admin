from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agent_mapper import AgentMapper
from dependency_engine import DependencyEngine
from goal_parser import GoalParser
from plan_validator import PlanValidator
from subplanner import SubPlanner
from task_decomposer import TaskDecomposer


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


class PlannerEngine:
  def __init__(self, root: str | Path) -> None:
    self.root = Path(root).resolve()
    self.log_path = self.root / "01_CORE" / "planner" / "planner.log"
    self.goal_parser = GoalParser()
    self.task_decomposer = TaskDecomposer()
    self.subplanner = SubPlanner()
    self.dependency_engine = DependencyEngine()
    self.agent_mapper = AgentMapper()
    self.plan_validator = PlanValidator()

  def create_plan(
    self,
    raw_goal: str,
    agents: list[dict[str, Any]],
    metadata: dict[str, Any] | None = None,
  ) -> dict[str, Any]:
    parsed = self.goal_parser.parse_goal(raw_goal, metadata=metadata)
    tasks = self.task_decomposer.decompose(parsed)
    subplans = self.subplanner.create_subplans(tasks)
    dependencies = self.dependency_engine.define_task_order(tasks)
    task_order = self.dependency_engine.topological_order(dependencies)
    mappings = self.agent_mapper.match_tasks_to_agents(tasks, agents)

    plan = {
      "generated_at": _utc_now_iso(),
      "goal": asdict(parsed),
      "tasks": [asdict(x) for x in tasks],
      "subplans": {
        task_id: [asdict(item) for item in rows]
        for task_id, rows in subplans.items()
      },
      "dependencies": [asdict(x) for x in dependencies],
      "task_order": task_order,
      "agent_mapping": [asdict(x) for x in mappings],
    }
    validation = self.plan_validator.verify_plan_integrity(plan)
    plan["validation"] = asdict(validation)
    self._log(
      "plan_generated",
      {
        "goal_title": parsed.title,
        "task_count": len(tasks),
        "valid": validation.valid,
        "issues": validation.issues,
        "warnings": validation.warnings,
      },
    )
    return plan

  def _log(self, event: str, payload: dict[str, Any]) -> None:
    self.log_path.parent.mkdir(parents=True, exist_ok=True)
    self.log_path.touch(exist_ok=True)
    with self.log_path.open("a", encoding="utf-8") as fp:
      fp.write(json.dumps({"time": _utc_now_iso(), "event": event, "payload": payload}, ensure_ascii=True) + "\n")


def main() -> int:
  root = Path(__file__).resolve().parents[2]
  engine = PlannerEngine(root)
  agents = [
    {"agent_id": "agent-alpha", "capabilities": ["analysis", "planning", "validation"]},
    {"agent_id": "agent-beta", "capabilities": ["execution", "reporting"]},
  ]
  plan = engine.create_plan(
    raw_goal="Build operational resilience plan\nConstraint: no downtime\nPriority: safety-first",
    agents=agents,
    metadata={"source": "demo"},
  )
  print(json.dumps(plan["validation"], indent=2))
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
