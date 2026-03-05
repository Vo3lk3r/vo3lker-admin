from __future__ import annotations

import datetime as dt
from typing import Any


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


class ReasoningEngine:
    """Interprets current system state and produces analyzable findings."""

    def analyze(self, system_map: dict[str, Any], queue: list[dict[str, Any]], memory: dict[str, Any]) -> dict[str, Any]:
        queue_size = len(queue)
        modules = system_map.get("modules", []) if isinstance(system_map, dict) else []
        agents = system_map.get("agents", []) if isinstance(system_map, dict) else []

        findings: list[dict[str, Any]] = []
        recommendations: list[dict[str, Any]] = []

        if queue_size > 10:
            findings.append(
                {
                    "id": "queue_backlog",
                    "severity": "high",
                    "detail": f"Queue backlog detected ({queue_size} queued tasks).",
                }
            )
            recommendations.append(
                {
                    "task": "scale_runners",
                    "reason": "Queue backlog exceeds threshold.",
                    "confidence": 0.9,
                }
            )
        elif queue_size > 0:
            findings.append(
                {
                    "id": "queue_active",
                    "severity": "info",
                    "detail": f"Queue has pending tasks ({queue_size}).",
                }
            )
            recommendations.append(
                {
                    "task": "dispatch_pending_tasks",
                    "reason": "Queue has pending tasks to process.",
                    "confidence": 0.8,
                }
            )
        else:
            findings.append(
                {
                    "id": "queue_idle",
                    "severity": "info",
                    "detail": "Queue is idle.",
                }
            )

        if not modules:
            findings.append(
                {
                    "id": "system_map_sparse",
                    "severity": "warn",
                    "detail": "System map has no modules; architecture visibility is low.",
                }
            )
            recommendations.append(
                {
                    "task": "refresh_system_map",
                    "reason": "System map is sparse or unavailable.",
                    "confidence": 0.7,
                }
            )

        if not agents:
            findings.append(
                {
                    "id": "agents_missing",
                    "severity": "warn",
                    "detail": "System map has no agents listed.",
                }
            )

        recent_failures = self._count_recent_failures(memory)
        if recent_failures > 0:
            findings.append(
                {
                    "id": "recent_failures",
                    "severity": "warn",
                    "detail": f"Recent task failures found in memory ({recent_failures}).",
                }
            )
            recommendations.append(
                {
                    "task": "run_self_repair",
                    "reason": "Recent failures indicate potential degradation.",
                    "confidence": 0.75,
                }
            )

        return {
            "generated_at": _now(),
            "inputs": {
                "queue_size": queue_size,
                "modules_count": len(modules),
                "agents_count": len(agents),
            },
            "findings": findings,
            "recommendations": recommendations,
        }

    def _count_recent_failures(self, memory: dict[str, Any]) -> int:
        task_history = memory.get("task_history", [])
        if not isinstance(task_history, list):
            return 0
        failures = 0
        for item in task_history[-50:]:
            if not isinstance(item, dict):
                continue
            status = str(item.get("status", "")).lower()
            if status in {"failed", "error", "blocked"}:
                failures += 1
        return failures
