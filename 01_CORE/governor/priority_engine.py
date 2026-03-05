from __future__ import annotations

from typing import Any

PRIORITY_ORDER = {
    "critical": 0,
    "high": 1,
    "normal": 2,
    "low": 3,
}


def _normalize_priority(value: str) -> str:
    val = str(value or "").strip().lower()
    return val if val in PRIORITY_ORDER else "normal"


def assign_priority(task: dict[str, Any]) -> str:
    source = str(task.get("source", "")).lower()
    task_type = str(task.get("type", "")).lower()
    action = str(task.get("action", "")).lower()

    if source == "incident":
        return "critical"
    if task_type in {"incident_response", "security"}:
        return "critical"
    if action in {"enable_quarantine", "create_incident_ticket"}:
        return "critical"
    if source == "manual" and action in {"run_workflow", "restore", "backup"}:
        return "high"
    if source == "autopilot":
        return "normal"
    if source == "civilization":
        return "normal"
    return _normalize_priority(str(task.get("priority", "low")))


def sort_tasks(tasks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    enriched = []
    for task in tasks:
        row = dict(task)
        row["priority"] = assign_priority(row)
        row["_priority_order"] = PRIORITY_ORDER[row["priority"]]
        enriched.append(row)

    enriched.sort(key=lambda t: (t["_priority_order"], str(t.get("created_at", "")), str(t.get("id", ""))))
    for row in enriched:
        row.pop("_priority_order", None)
    return enriched
