from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
AUTOPILOT_QUEUE = ROOT / "01_CORE" / "autopilot" / "task_queue.json"
INCIDENT_LOG = ROOT / "01_CORE" / "incident" / "incident_log.json"
WORKFLOWS_FILE = ROOT / "01_CORE" / "civilization" / "workflows" / "workflows.json"
COMMAND_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "command.log"


def _now_iso8601() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def _parse_time(value: str) -> datetime | None:
    try:
        ts = datetime.fromisoformat(value)
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        return ts
    except Exception:
        return None


def _collect_autopilot_tasks() -> list[dict[str, Any]]:
    rows = _read_json(AUTOPILOT_QUEUE, [])
    if not isinstance(rows, list):
        return []
    tasks = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        if str(row.get("status", "")).lower() != "queued":
            continue
        task_id = str(row.get("id", ""))
        action = str(row.get("type", "")).lower()
        tasks.append(
            {
                "id": f"governor_autopilot_{task_id}",
                "source": "autopilot",
                "type": "autopilot_action",
                "action": action,
                "title": f"Autopilot task: {action}",
                "created_at": _now_iso8601(),
                "payload": row,
            }
        )
    return tasks


def _collect_incident_tasks() -> list[dict[str, Any]]:
    rows = _read_json(INCIDENT_LOG, [])
    if not isinstance(rows, list):
        return []
    if not rows:
        return []
    last = rows[-1]
    if not isinstance(last, dict):
        return []

    ts = _parse_time(str(last.get("time", "")))
    if ts is None:
        return []
    if ts < (datetime.now(timezone.utc) - timedelta(minutes=20)):
        return []

    return [
        {
            "id": f"governor_incident_{str(last.get('time', '')).replace(':', '').replace('-', '')}",
            "source": "incident",
            "type": "incident_response",
            "action": "incident_followup",
            "title": "Incident threshold exceeded",
            "created_at": _now_iso8601(),
            "payload": last,
        }
    ]


def _collect_civilization_tasks() -> list[dict[str, Any]]:
    data = _read_json(WORKFLOWS_FILE, {})
    workflows = data.get("workflows", []) if isinstance(data, dict) else []
    if not isinstance(workflows, list):
        return []

    tasks = []
    for wf in workflows:
        if not isinstance(wf, dict):
            continue
        wf_id = str(wf.get("id", "")).strip()
        if not wf_id:
            continue
        tasks.append(
            {
                "id": f"governor_workflow_{wf_id}",
                "source": "civilization",
                "type": "workflow_supervision",
                "action": "run_workflow",
                "title": f"Workflow supervision: {wf_id}",
                "created_at": _now_iso8601(),
                "payload": {"workflow_id": wf_id},
            }
        )
    return tasks


def _collect_manual_tasks() -> list[dict[str, Any]]:
    if not COMMAND_LOG.exists():
        return []
    lines = COMMAND_LOG.read_text(encoding="utf-8", errors="replace").splitlines()[-50:]
    tasks: list[dict[str, Any]] = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(row, dict):
            continue
        event = str(row.get("event", "")).lower()
        if not event.startswith("cli_"):
            continue
        action = event.replace("cli_", "")
        ts = str(row.get("time", _now_iso8601()))
        tasks.append(
            {
                "id": f"governor_manual_{action}_{ts.replace(':', '').replace('-', '')}",
                "source": "manual",
                "type": "manual_command",
                "action": action,
                "title": f"Manual command observed: {action}",
                "created_at": _now_iso8601(),
                "payload": row,
            }
        )
    return tasks


def collect_tasks() -> list[dict[str, Any]]:
    tasks = []
    tasks.extend(_collect_autopilot_tasks())
    tasks.extend(_collect_incident_tasks())
    tasks.extend(_collect_civilization_tasks())
    tasks.extend(_collect_manual_tasks())

    unique: dict[str, dict[str, Any]] = {}
    for task in tasks:
        unique[str(task.get("id", ""))] = task
    return list(unique.values())
