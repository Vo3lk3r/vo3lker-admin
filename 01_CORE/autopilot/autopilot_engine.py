from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

from agent_dispatcher import dispatch_agents
from goal_manager import create_goals
from learning_loop import learn_from_outcomes
from planner_interface import plan_workflows
from result_evaluator import evaluate_results
from retry_engine import retry_failed_tasks
from task_generator import generate_tasks
from task_queue_controller import TaskQueueController
from workflow_executor import execute_workflows

BASE_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = BASE_DIR.parent.parent
LOG_PATH = BASE_DIR / "autopilot.log"
QUEUE_PATH = BASE_DIR / "autopilot_queue.json"


def _log(message: str) -> None:
  LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
  with LOG_PATH.open("a", encoding="utf-8") as handle:
    handle.write(f"{dt.datetime.now(dt.UTC).isoformat()} {message}\n")


def control_autonomy_level(requested_level: float) -> float:
  return max(0.1, min(1.0, requested_level))


def run_autopilot_engine(objective: str, autonomy_level: float = 0.7) -> dict:
  _log("autopilot run started")
  level = control_autonomy_level(autonomy_level)
  goals = create_goals(objective, autonomy_level=level)
  tasks = generate_tasks(goals)
  workflow = plan_workflows(tasks)

  queue = TaskQueueController(QUEUE_PATH)
  queue_state = queue.enqueue(workflow)
  active_workflow = queue.dequeue() or workflow

  dispatched = dispatch_agents(active_workflow)
  execution = execute_workflows(dispatched, level)
  evaluation = evaluate_results(execution)
  retries = retry_failed_tasks(evaluation)
  learning = learn_from_outcomes(evaluation, retries)

  result = {
    "objective": objective,
    "autonomy_level": level,
    "goals": goals,
    "tasks": tasks,
    "workflow": workflow,
    "queue": queue_state,
    "dispatched": dispatched,
    "execution": execution,
    "evaluation": evaluation,
    "retries": retries,
    "learning": learning,
    "generated_at": dt.datetime.now(dt.UTC).isoformat(),
  }

  state_file = BASE_DIR / "data" / "autopilot_state.json"
  state_file.parent.mkdir(parents=True, exist_ok=True)
  state_file.write_text(json.dumps(result, indent=2), encoding="utf-8")

  strategy_feed = WORKSPACE_ROOT / "01_CORE" / "strategy" / "autopilot_feed.json"
  strategy_feed.parent.mkdir(parents=True, exist_ok=True)
  strategy_feed.write_text(json.dumps(result, indent=2), encoding="utf-8")

  _log(
    "autopilot run completed "
    f"objective={objective} score={evaluation['score']} retries={retries['count']} autonomy={level}"
  )
  return {**result, "state_file": str(state_file), "strategy_feed": str(strategy_feed)}


def _build_parser() -> argparse.ArgumentParser:
  parser = argparse.ArgumentParser(description="VO3LK3R Autopilot Engine")
  parser.add_argument("--objective", default="execute autonomous improvement cycle", help="Autopilot objective")
  parser.add_argument("--autonomy", type=float, default=0.7, help="Autonomy level between 0 and 1")
  parser.add_argument("--json", action="store_true", help="Print JSON output")
  return parser


def main() -> None:
  args = _build_parser().parse_args()
  result = run_autopilot_engine(args.objective, args.autonomy)
  if args.json:
    print(json.dumps(result, indent=2))
    return
  print("status: ok")
  print(f"objective: {result['objective']}")
  print(f"autonomy_level: {result['autonomy_level']}")
  print(f"score: {result['evaluation']['score']}")
  print(f"retries: {result['retries']['count']}")
  print(f"strategy_feed: {result['strategy_feed']}")
  print(f"log: {LOG_PATH}")


if __name__ == "__main__":
  main()
