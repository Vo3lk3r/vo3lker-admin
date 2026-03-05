from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

from agent_selector import select_agents
from context_manager import build_context
from error_handler import handle_errors
from execution_controller import execute_workflow
from monitoring_layer import monitor_system
from optimization_engine import optimize_performance
from request_parser import parse_request
from task_decomposer import decompose_tasks
from task_queue_manager import TaskQueueManager
from tool_router import route_tools
from workflow_builder import build_workflow

BASE_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = BASE_DIR.parent.parent
LOG_PATH = BASE_DIR / "orchestrator.log"
QUEUE_PATH = BASE_DIR / "data" / "master_task_queue.json"


def _log(message: str) -> None:
  LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
  with LOG_PATH.open("a", encoding="utf-8") as handle:
    handle.write(f"{dt.datetime.now(dt.UTC).isoformat()} {message}\n")


def _persist(path: Path, payload: dict) -> Path:
  path.parent.mkdir(parents=True, exist_ok=True)
  path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
  return path


def run_master_orchestrator(request: str) -> dict:
  _log("master orchestrator run started")
  parsed = parse_request(request)
  decomposed = decompose_tasks(parsed)
  selected = select_agents(decomposed)
  workflow = build_workflow(selected)
  routed = route_tools(workflow)
  context = build_context(WORKSPACE_ROOT, parsed)

  queue = TaskQueueManager(QUEUE_PATH)
  queue_state = queue.enqueue_workflow(routed)
  queued_workflow = queue.dequeue_workflow() or routed

  execution = execute_workflow(queued_workflow, context)
  monitoring = monitor_system(execution, queue_state)
  errors = []
  if execution.get("count", 0) == 0:
    errors.append("empty execution result")
  err_state = handle_errors(errors)
  optimization = optimize_performance(monitoring, execution)

  result = {
    "request": request,
    "parsed": parsed,
    "decomposed": decomposed,
    "selected": selected,
    "workflow": routed,
    "queue": queue_state,
    "context": context,
    "execution": execution,
    "monitoring": monitoring,
    "errors": err_state,
    "optimization": optimization,
  }

  _persist(BASE_DIR / "data" / "master_orchestrator_state.json", result)
  strategy_feed = _persist(WORKSPACE_ROOT / "01_CORE" / "strategy" / "master_orchestrator_feed.json", result)
  _log(
    "master orchestrator run completed "
    f"intent={parsed['intent']} "
    f"steps={execution['count']} "
    f"throughput={optimization['throughput_score']}"
  )
  return {**result, "strategy_feed": str(strategy_feed)}


def _build_parser() -> argparse.ArgumentParser:
  parser = argparse.ArgumentParser(description="VO3LK3R Master Orchestrator")
  parser.add_argument("--request", default="create and execute workflow optimize performance", help="Input request")
  parser.add_argument("--json", action="store_true", help="Print JSON output")
  return parser


def main() -> None:
  args = _build_parser().parse_args()
  result = run_master_orchestrator(args.request)
  if args.json:
    print(json.dumps(result, indent=2))
    return
  print("status: ok")
  print(f"intent: {result['parsed']['intent']}")
  print(f"steps_executed: {result['execution']['count']}")
  print(f"throughput: {result['optimization']['throughput_score']}")
  print(f"strategy_feed: {result['strategy_feed']}")
  print(f"log: {LOG_PATH}")


if __name__ == "__main__":
  main()
