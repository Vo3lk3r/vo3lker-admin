from __future__ import annotations

import json
from pathlib import Path

from agent_status_api import get_agent_status
from economy_api import get_economy_metrics
from logs_api import get_logs
from metrics_api import collect_metrics
from strategy_api import get_strategy
from workflow_api import get_task_queue, get_workflows


def _read_json(path: Path) -> dict | None:
  if not path.exists():
    return None
  try:
    return json.loads(path.read_text(encoding="utf-8"))
  except (OSError, json.JSONDecodeError):
    return None


def get_control_center_payload(workspace_root: Path) -> dict:
  manifest = _read_json(workspace_root / "01_CORE" / "control_center" / "control_center_manifest.json")
  latest = _read_json(workspace_root / "01_CORE" / "dev_agent" / "data" / "control_center_manifest_latest.json")
  return {
    "manifest": manifest or {},
    "latest": latest or {},
  }


def get_dashboard_payload(workspace_root: Path, dashboard_log: Path) -> dict:
  metrics = collect_metrics(workspace_root, dashboard_log)
  agents = get_agent_status(workspace_root)
  workflows = get_workflows(workspace_root)
  queue = get_task_queue(workspace_root)
  logs = get_logs(dashboard_log, limit=120)
  economy = get_economy_metrics(workspace_root)
  strategy = get_strategy(workspace_root)
  observability = _read_json(workspace_root / "01_CORE" / "observability" / "data" / "observability_summary.json")
  control_center = get_control_center_payload(workspace_root)

  return {
    "status": "ok",
    "metrics": metrics,
    "agents": agents,
    "workflows": workflows,
    "queue": queue,
    "usage": metrics["usage"],
    "economy": economy,
    "strategy": strategy,
    "observability": observability or {},
    "control_center": control_center,
    "logs": logs,
  }
