from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from civilization.governance.enforcement import enforce_workflow_step
from civilization.workflows.workflow_engine import load_workflows

ROOT = Path(__file__).resolve().parents[3]
REPORT_FILE = ROOT / "04_OUTPUT" / "simulation_report.json"
LOG_FILE = ROOT / "01_CORE" / "civilization" / "scripts" / "civilization_actions.log.jsonl"


def _now_iso8601() -> str:
    return datetime.now(timezone.utc).isoformat()


def _append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def _log_action(event: str, payload: dict[str, Any]) -> None:
    _append_jsonl(
        LOG_FILE,
        {"ts": _now_iso8601(), "component": "simulation", "event": event, "payload": payload},
    )


def _get_workflow(workflow_id: str) -> dict[str, Any]:
    for workflow in load_workflows():
        if workflow.get("id") == workflow_id:
            return workflow
    raise ValueError(f"Workflow not found: {workflow_id}")


def simulate_workflow(ticket_id: str, workflow_id: str) -> dict[str, Any]:
    workflow = _get_workflow(workflow_id)
    steps = workflow.get("steps", [])
    if not isinstance(steps, list):
        raise ValueError("Workflow steps must be a list")

    step_results: list[dict[str, Any]] = []
    state = "done"

    for step in steps:
        step_id = str(step.get("id", "unknown"))

        if bool(step.get("destructive", False)):
            step_results.append(
                {
                    "step_id": step_id,
                    "decision": "skip",
                    "reason": "destructive_action_skipped_in_simulation",
                }
            )
            _log_action("simulation_step_skipped", {"ticket_id": ticket_id, "workflow_id": workflow_id, "step_id": step_id})
            continue

        policy = enforce_workflow_step(workflow_id=workflow_id, step=step, ticket_id=ticket_id)
        if not policy.get("allowed", False):
            state = "blocked"
            step_results.append(
                {
                    "step_id": step_id,
                    "decision": "block",
                    "reason": policy.get("reason", "policy_blocked"),
                }
            )
            _log_action(
                "simulation_step_blocked",
                {"ticket_id": ticket_id, "workflow_id": workflow_id, "step_id": step_id, "reason": policy.get("reason", "policy_blocked")},
            )
            break

        step_results.append(
            {
                "step_id": step_id,
                "decision": "simulate",
                "reason": "safe_step_simulated",
            }
        )
        _log_action("simulation_step_done", {"ticket_id": ticket_id, "workflow_id": workflow_id, "step_id": step_id})

    report = {
        "generated_at": _now_iso8601(),
        "ticket_id": ticket_id,
        "workflow_id": workflow_id,
        "state": state,
        "steps": step_results,
    }
    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    REPORT_FILE.write_text(json.dumps(report, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    _log_action("simulation_report_written", {"path": str(REPORT_FILE), "ticket_id": ticket_id, "workflow_id": workflow_id, "state": state})
    return report


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run workflow simulation mode")
    parser.add_argument("--ticket-id", required=True)
    parser.add_argument("--workflow-id", required=True)
    args = parser.parse_args()

    print(json.dumps(simulate_workflow(args.ticket_id, args.workflow_id), ensure_ascii=True, indent=2))
