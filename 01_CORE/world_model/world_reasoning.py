from __future__ import annotations

import datetime as dt
from typing import Any


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


class WorldReasoning:
    """Analyzes global state and emits actionable world-model insights."""

    def analyze(self, state: dict[str, Any]) -> dict[str, Any]:
        findings: list[dict[str, Any]] = []
        improvements: list[dict[str, Any]] = []
        decisions_feed: list[dict[str, Any]] = []

        system = state.get("system", {}) if isinstance(state, dict) else {}
        queue_size = int(system.get("queue_size", 0))
        trust_score = float(system.get("trust_score", 0.0))

        if queue_size > 20:
            findings.append(
                {
                    "id": "runner_failure_risk",
                    "severity": "high",
                    "detail": f"Queue backlog is high ({queue_size}).",
                }
            )
            improvements.append(
                {
                    "suggestion": "increase_runner_capacity",
                    "reason": "Queue backlog exceeds threshold.",
                    "priority": 1,
                }
            )
            decisions_feed.append(
                {
                    "target": "Autopilot Engine",
                    "action": "schedule_scale_out",
                    "priority": 1,
                    "reason": "Queue backlog high.",
                }
            )

        if trust_score < 0.5:
            findings.append(
                {
                    "id": "trust_low",
                    "severity": "high",
                    "detail": f"Trust score is low ({trust_score:.2f}).",
                }
            )
            improvements.append(
                {
                    "suggestion": "enforce_manual_approval",
                    "reason": "Low trust score requires stricter control.",
                    "priority": 1,
                }
            )
            decisions_feed.append(
                {
                    "target": "Meta Governor",
                    "action": "tighten_policy_mode",
                    "priority": 1,
                    "reason": "Trust score below safe threshold.",
                }
            )

        projects = state.get("projects", {}) if isinstance(state, dict) else {}
        project_avg = float(projects.get("average_progress", 0.0))
        if project_avg < 0.5:
            findings.append(
                {
                    "id": "project_velocity_low",
                    "severity": "warn",
                    "detail": f"Average project progress is low ({project_avg:.2f}).",
                }
            )
            improvements.append(
                {
                    "suggestion": "rebalance_project_backlog",
                    "reason": "Project velocity can be improved.",
                    "priority": 2,
                }
            )

        decisions_feed.append(
            {
                "target": "System Brain",
                "action": "sync_world_context",
                "priority": 2,
                "reason": "Refresh Brain context from latest world model.",
            }
        )

        return {
            "generated_at": _now(),
            "findings": findings,
            "improvements": sorted(improvements, key=lambda x: int(x["priority"])),
            "decisions_feed": sorted(decisions_feed, key=lambda x: int(x["priority"])),
        }
