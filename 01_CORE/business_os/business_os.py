from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

from analytics_engine import build_analytics_snapshot
from automation_engine import automate_workflows
from business_dashboard import build_business_dashboard
from decision_engine import make_decisions
from operations_engine import coordinate_operations
from performance_engine import analyze_performance
from process_engine import manage_business_processes
from resource_manager import allocate_resources
from risk_manager import manage_risk
from strategy_controller import manage_strategies
from vision_engine import define_business_vision

BASE_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = BASE_DIR.parent.parent
LOG_PATH = BASE_DIR / "business.log"


def _log(message: str) -> None:
  LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
  with LOG_PATH.open("a", encoding="utf-8") as handle:
    handle.write(f"{dt.datetime.now(dt.UTC).isoformat()} {message}\n")


def _persist(path: Path, payload: dict) -> Path:
  path.parent.mkdir(parents=True, exist_ok=True)
  path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
  return path


def run_business_os() -> dict:
  _log("business os run started")
  vision = define_business_vision()
  strategies = manage_strategies(WORKSPACE_ROOT)
  operations = coordinate_operations(WORKSPACE_ROOT)
  resources = allocate_resources(operations)
  process_state = manage_business_processes(strategies, resources)
  performance = analyze_performance(strategies)
  risk_state = manage_risk(performance, process_state)
  decisions = make_decisions(process_state, risk_state)
  automation = automate_workflows(decisions, risk_state)
  analytics = build_analytics_snapshot(performance, automation, resources)
  dashboard = build_business_dashboard(vision, strategies, operations, process_state, performance, risk_state, analytics)

  _persist(BASE_DIR / "data" / "business_dashboard.json", dashboard)
  strategy_feed = _persist(
    WORKSPACE_ROOT / "01_CORE" / "strategy" / "business_os_feed.json",
    {
      "vision": vision,
      "strategies": {"ready_feeds": strategies.get("ready_feeds", 0)},
      "operations": operations,
      "resources": resources,
      "process": process_state,
      "performance": performance,
      "risk": risk_state,
      "decisions": decisions,
      "automation": automation,
      "analytics": analytics,
      "dashboard": dashboard,
    },
  )

  result = {
    "vision": vision,
    "strategies": strategies,
    "operations": operations,
    "resources": resources,
    "process": process_state,
    "performance": performance,
    "risk": risk_state,
    "decisions": decisions,
    "automation": automation,
    "analytics": analytics,
    "dashboard": dashboard,
    "strategy_feed": str(strategy_feed),
  }
  _log(
    "business os run completed "
    f"ready_feeds={strategies['ready_feeds']} "
    f"performance={performance['business_performance_score']} "
    f"risk={risk_state['risk_level']}"
  )
  return result


def _build_parser() -> argparse.ArgumentParser:
  parser = argparse.ArgumentParser(description="VO3LK3R Business Operating System")
  parser.add_argument("--json", action="store_true", help="Print JSON output")
  return parser


def main() -> None:
  args = _build_parser().parse_args()
  result = run_business_os()
  if args.json:
    print(json.dumps(result, indent=2))
    return
  print("status: ok")
  print(f"ready_feeds: {result['strategies']['ready_feeds']}")
  print(f"performance_score: {result['performance']['business_performance_score']}")
  print(f"risk_level: {result['risk']['risk_level']}")
  print(f"strategy_feed: {result['strategy_feed']}")
  print(f"log: {LOG_PATH}")


if __name__ == "__main__":
  main()
