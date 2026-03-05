from __future__ import annotations

import datetime as dt
from typing import Any


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


class DecisionEngine:
    """Prioritizes executable decisions from reasoning recommendations."""

    PRIORITY_BY_TASK = {
        "restart_dashboard": 1,
        "run_self_repair": 2,
        "scale_runners": 3,
        "dispatch_pending_tasks": 4,
        "refresh_system_map": 5,
    }

    AGENT_BY_TASK = {
        "restart_dashboard": "repair_agent",
        "run_self_repair": "repair_agent",
        "scale_runners": "architect_agent",
        "dispatch_pending_tasks": "executor_agent",
        "refresh_system_map": "planner_agent",
    }

    def generate(self, reasoning_output: dict[str, Any], dashboard_online: bool) -> list[dict[str, Any]]:
        decisions: list[dict[str, Any]] = []

        if not dashboard_online:
            decisions.append(
                {
                    "task": "restart_dashboard",
                    "priority": 1,
                    "reason": "dashboard offline",
                    "selected_runner": "repair_agent",
                    "approved": True,
                    "created_at": _now(),
                }
            )

        for item in reasoning_output.get("recommendations", []):
            if not isinstance(item, dict):
                continue
            task = str(item.get("task", "")).strip()
            if not task:
                continue
            decisions.append(
                {
                    "task": task,
                    "priority": self.PRIORITY_BY_TASK.get(task, 9),
                    "reason": str(item.get("reason", "reasoning recommendation")),
                    "selected_runner": self.AGENT_BY_TASK.get(task, "planner_agent"),
                    "approved": True,
                    "confidence": float(item.get("confidence", 0.5)),
                    "created_at": _now(),
                }
            )

        unique: dict[str, dict[str, Any]] = {}
        for row in decisions:
            task = row["task"]
            current = unique.get(task)
            if current is None or int(row["priority"]) < int(current["priority"]):
                unique[task] = row

        ordered = sorted(unique.values(), key=lambda d: (int(d["priority"]), d["task"]))
        return ordered
