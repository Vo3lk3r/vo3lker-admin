from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

from agent_monitor import monitor_agents
from alert_engine import generate_alerts
from anomaly_detector import detect_anomalies
from dashboard_engine import build_dashboard
from health_monitor import monitor_system
from log_engine import capture_logs, read_recent_logs
from metrics_engine import collect_system_metrics
from root_cause_analyzer import analyze_root_causes
from trace_engine import trace_workflow_steps
from workflow_monitor import trace_workflows

BASE_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = BASE_DIR.parent.parent
LOG_PATH = BASE_DIR / "observability.log"


def _log(message: str, level: str = "INFO") -> None:
  capture_logs(LOG_PATH, "observability_engine", level, message)


def run_observability_engine() -> dict:
  _log("observability run started")
  metrics = collect_system_metrics(WORKSPACE_ROOT)
  workflow_state = trace_workflows(WORKSPACE_ROOT)
  agent_state = monitor_agents(WORKSPACE_ROOT)
  trace_state = trace_workflow_steps(workflow_state)
  anomalies = detect_anomalies(metrics, workflow_state, agent_state)
  health = monitor_system(metrics, anomalies)
  alerts = generate_alerts(anomalies, health)
  recent_logs = read_recent_logs(LOG_PATH, limit=150)
  root_cause = analyze_root_causes(anomalies, recent_logs)
  dashboard = build_dashboard(metrics, health, anomalies, alerts, root_cause)

  payload = {
    "metrics": metrics,
    "workflow_trace": workflow_state,
    "agent_monitor": agent_state,
    "trace_state": trace_state,
    "anomalies": anomalies,
    "health": health,
    "alerts": alerts,
    "root_cause": root_cause,
    "dashboard": dashboard,
    "generated_at": dt.datetime.now(dt.UTC).isoformat(),
  }

  out = BASE_DIR / "data" / "observability_state.json"
  out.parent.mkdir(parents=True, exist_ok=True)
  out.write_text(json.dumps(payload, indent=2), encoding="utf-8")

  strategy_feed = WORKSPACE_ROOT / "01_CORE" / "strategy" / "observability_feed.json"
  strategy_feed.parent.mkdir(parents=True, exist_ok=True)
  strategy_feed.write_text(json.dumps(payload, indent=2), encoding="utf-8")

  _log(
    "observability run completed "
    f"anomalies={anomalies['count']} "
    f"alerts={alerts['count']} "
    f"health={health['status']}"
  )
  return {**payload, "state_file": str(out), "strategy_feed": str(strategy_feed)}


def _build_parser() -> argparse.ArgumentParser:
  parser = argparse.ArgumentParser(description="VO3LK3R Observability Engine")
  parser.add_argument("--json", action="store_true", help="Print JSON output")
  return parser


def main() -> None:
  args = _build_parser().parse_args()
  result = run_observability_engine()
  if args.json:
    print(json.dumps(result, indent=2))
    return
  print("status: ok")
  print(f"health: {result['health']['status']}")
  print(f"anomalies: {result['anomalies']['count']}")
  print(f"alerts: {result['alerts']['count']}")
  print(f"strategy_feed: {result['strategy_feed']}")
  print(f"log: {LOG_PATH}")


if __name__ == "__main__":
  main()
