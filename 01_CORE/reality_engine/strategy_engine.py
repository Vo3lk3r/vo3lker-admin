from __future__ import annotations

import datetime as dt
from typing import Any


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


class StrategyEngine:
    """Generates strategic recommendations from goals, projects, finance, and system state."""

    def generate(
        self,
        goals: dict[str, Any],
        project_state: dict[str, Any],
        business_graph: dict[str, Any],
        finance: dict[str, Any],
        system_state: dict[str, Any],
    ) -> dict[str, Any]:
        recommendations: list[dict[str, Any]] = []
        findings: list[dict[str, Any]] = []

        target = float(goals.get("monthly_target", 0.0))
        revenue = float(finance.get("revenue", 0.0))
        queue_size = int(system_state.get("queue_size", 0))
        trust_score = float(system_state.get("trust_score", 0.0))

        if revenue < target:
            gap = max(0.0, target - revenue)
            findings.append({"id": "revenue_gap", "detail": f"Revenue gap: {gap:.2f}", "severity": "high"})
            recommendations.append(
                {
                    "action": "launch_new_automation",
                    "reason": "Revenue below monthly target.",
                    "impact": 9,
                    "effort": 6,
                    "risk": 4,
                    "target": "Autopilot Engine",
                }
            )

        projects = project_state.get("projects", []) if isinstance(project_state, dict) else []
        low_progress = [p for p in projects if isinstance(p, dict) and float(p.get("progress", 0.0)) < 0.5]
        if low_progress:
            findings.append(
                {
                    "id": "project_velocity_low",
                    "detail": f"{len(low_progress)} projects below 50% progress.",
                    "severity": "warn",
                }
            )
            recommendations.append(
                {
                    "action": "focus_execution_sprint",
                    "reason": "Raise project completion velocity.",
                    "impact": 8,
                    "effort": 5,
                    "risk": 3,
                    "target": "System Brain",
                }
            )

        if queue_size > 15:
            findings.append({"id": "queue_backlog", "detail": f"Queue backlog: {queue_size}.", "severity": "high"})
            recommendations.append(
                {
                    "action": "scale_runner_capacity",
                    "reason": "System backlog threatens delivery.",
                    "impact": 8,
                    "effort": 4,
                    "risk": 3,
                    "target": "Meta Governor",
                }
            )

        if trust_score < 0.5:
            findings.append({"id": "trust_low", "detail": f"Trust score is low: {trust_score:.2f}.", "severity": "high"})
            recommendations.append(
                {
                    "action": "enforce_manual_gate",
                    "reason": "Protect system under low trust.",
                    "impact": 10,
                    "effort": 2,
                    "risk": 2,
                    "target": "Meta Governor",
                }
            )

        streams = business_graph.get("streams", []) if isinstance(business_graph, dict) else []
        if isinstance(streams, list) and len(streams) < 3:
            recommendations.append(
                {
                    "action": "diversify_revenue_streams",
                    "reason": "Business concentration risk detected.",
                    "impact": 7,
                    "effort": 7,
                    "risk": 5,
                    "target": "Autopilot Engine",
                }
            )

        return {
            "generated_at": _now(),
            "findings": findings,
            "recommendations": recommendations,
        }
