from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from governor.priority_engine import sort_tasks
from governor.task_planner import collect_tasks

ROOT = Path(__file__).resolve().parents[2]
QUEUE_FILE = ROOT / "01_CORE" / "queue" / "queue.json"
STATUS_FILE = ROOT / "01_CORE" / "monitoring" / "system_status.json"
AUTOPILOT_QUEUE = ROOT / "01_CORE" / "autopilot" / "task_queue.json"
STATE_FILE = ROOT / "01_CORE" / "governor" / "governor_state.json"
GOVERNOR_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "governor.log"
PRIORITY_TO_QUEUE = {"critical": 1, "high": 2, "normal": 3, "low": 4}
AGENTS_REGISTRY_FILE = ROOT / "01_CORE" / "agent_factory" / "registry" / "agents_registry.json"


def _now_iso8601() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def _append_log(event: str, payload: dict[str, Any]) -> None:
    GOVERNOR_LOG.parent.mkdir(parents=True, exist_ok=True)
    row = {"time": _now_iso8601(), "event": event, "payload": payload}
    with GOVERNOR_LOG.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def list_active_agents() -> list[dict[str, Any]]:
    data = _read_json(AGENTS_REGISTRY_FILE, {"agents": []})
    rows = data.get("agents", []) if isinstance(data, dict) else []
    if not isinstance(rows, list):
        return []
    active = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        if str(row.get("status", "")).lower() == "active":
            active.append(
                {
                    "agent_id": str(row.get("agent_id", "")),
                    "role": str(row.get("role", "")),
                    "version": str(row.get("version", "")),
                    "path": str(row.get("path", "")),
                }
            )
    return active


def _queue_contains(queue_rows: list[dict[str, Any]], task_id: str) -> bool:
    for row in queue_rows:
        if not isinstance(row, dict):
            continue
        if str(row.get("id", "")) == task_id:
            return True
    return False


def _schedule_tasks(prioritized_tasks: list[dict[str, Any]]) -> dict[str, int]:
    queue_rows = _read_json(QUEUE_FILE, [])
    if not isinstance(queue_rows, list):
        queue_rows = []

    added = 0
    for task in prioritized_tasks:
        task_id = str(task.get("id", ""))
        if not task_id or _queue_contains(queue_rows, task_id):
            continue

        priority_level = str(task.get("priority", "normal")).lower()
        queue_rows.append(
            {
                "id": task_id,
                "title": str(task.get("title", "Governor task")),
                "goal": str(task.get("action", "governor_action")),
                "type": str(task.get("type", "governor_task")),
                "priority": PRIORITY_TO_QUEUE.get(priority_level, 3),
                "risk": "low",
                "payload": {
                    "source": str(task.get("source", "governor")),
                    "task": task,
                    "network": False,
                    "destructive": False,
                },
                "status": "queued",
                "approval_token": "",
                "created_at": _now_iso8601(),
                "planned_at": None,
                "started_at": None,
                "ended_at": None,
                "runner": "",
                "plan": [],
                "result": {},
            }
        )
        added += 1

    _write_json(QUEUE_FILE, queue_rows)
    return {"queued_total": len(queue_rows), "added": added}


def _monitor_results() -> dict[str, Any]:
    queue_rows = _read_json(QUEUE_FILE, [])
    if not isinstance(queue_rows, list):
        queue_rows = []

    counts = {"queued": 0, "running": 0, "done": 0, "failed": 0, "blocked": 0}
    for row in queue_rows:
        if not isinstance(row, dict):
            continue
        status = str(row.get("status", "")).lower()
        if status in counts:
            counts[status] += 1

    system_health = _read_json(STATUS_FILE, {})
    autopilot_rows = _read_json(AUTOPILOT_QUEUE, [])
    autopilot_queued = 0
    if isinstance(autopilot_rows, list):
        autopilot_queued = sum(1 for row in autopilot_rows if isinstance(row, dict) and str(row.get("status", "")).lower() == "queued")

    return {
        "queue_counts": counts,
        "autopilot_queued": autopilot_queued,
        "system_status": system_health,
    }


def process_once() -> dict[str, Any]:
    tasks = collect_tasks()
    prioritized = sort_tasks(tasks)
    schedule_stats = _schedule_tasks(prioritized)
    monitor = _monitor_results()

    state = {
        "current_tasks": prioritized[:50],
        "system_health": monitor["system_status"],
        "last_decision": {
            "time": _now_iso8601(),
            "planned_tasks": len(tasks),
            "scheduled_added": schedule_stats["added"],
            "priority_top": prioritized[0]["priority"] if prioritized else "none",
            "autopilot_queued": monitor["autopilot_queued"],
            "queue_counts": monitor["queue_counts"],
        },
    }
    _write_json(STATE_FILE, state)
    _append_log("governor_cycle", state["last_decision"])

    return {
        "ok": True,
        "planned": len(tasks),
        "scheduled_added": schedule_stats["added"],
        "queued_total": schedule_stats["queued_total"],
        "top_priority": state["last_decision"]["priority_top"],
    }


def run_loop() -> None:
    _append_log("governor_start", {"sleep_seconds": 20})
    while True:
        try:
            process_once()
        except Exception as exc:
            _append_log("governor_error", {"error": str(exc)})
        time.sleep(20)


def main() -> int:
    parser = argparse.ArgumentParser(description="VO3LK3R Governor Engine")
    parser.add_argument("--once", action="store_true", help="Run one governor cycle")
    args = parser.parse_args()

    if args.once:
        result = process_once()
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0

    run_loop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
