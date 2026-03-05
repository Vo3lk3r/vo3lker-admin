from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from civilization.governance.enforcement import enforce_workflow_step
from civilization.tickets.ticket_engine import update_ticket_status
from guardian.integration.runner_guard import execute_guarded

ROOT = Path(__file__).resolve().parents[3]
WORKFLOWS_FILE = ROOT / "01_CORE" / "civilization" / "workflows" / "workflows.json"
LOG_FILE = ROOT / "01_CORE" / "civilization" / "scripts" / "civilization_actions.log.jsonl"
WORKFLOW_LOG_FILE = ROOT / "01_CORE" / "monitoring" / "logs" / "workflow.log"
WORKFLOW_STATES = {"draft", "queued", "running", "blocked", "done", "failed"}


def _now_iso8601() -> str:
    return datetime.now(timezone.utc).isoformat()


def _ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _log_action(event: str, payload: dict[str, Any]) -> None:
    _ensure_parent(LOG_FILE)
    entry = {"ts": _now_iso8601(), "component": "workflows", "event": event, "payload": payload}
    with LOG_FILE.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=True) + "\n")
    _ensure_parent(WORKFLOW_LOG_FILE)
    with WORKFLOW_LOG_FILE.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=True) + "\n")


def load_workflows() -> list[dict[str, Any]]:
    payload = _read_json(WORKFLOWS_FILE, {"workflows": []})
    workflows = payload.get("workflows", []) if isinstance(payload, dict) else []
    if not isinstance(workflows, list):
        raise ValueError("workflows.json must contain a workflows array")
    _log_action("load_workflows", {"count": len(workflows)})
    return workflows


def _get_workflow(workflow_id: str) -> dict[str, Any]:
    for workflow in load_workflows():
        if str(workflow.get("id")) == workflow_id:
            return workflow
    raise ValueError(f"Workflow not found: {workflow_id}")


def run_workflow(ticket_id: str, workflow_id: str) -> dict[str, Any]:
    workflow = _get_workflow(workflow_id)
    steps = workflow.get("steps", [])
    if not isinstance(steps, list):
        raise ValueError("Workflow steps must be a list")

    state = "running"
    if state not in WORKFLOW_STATES:
        raise ValueError("Invalid workflow state")

    _log_action("workflow_start", {"ticket_id": ticket_id, "workflow_id": workflow_id, "state": state})
    update_ticket_status(ticket_id, "running")
    step_results: list[dict[str, Any]] = []

    for step in steps:
        step_id = str(step.get("id", "unknown"))
        _log_action("workflow_step_start", {"ticket_id": ticket_id, "workflow_id": workflow_id, "step_id": step_id})

        guard_params = {
            "path": str(step.get("path", step.get("target_path", ""))),
            "command": str(step.get("command", "")),
            "network": bool(step.get("network", False)),
            "destructive": bool(step.get("destructive", False)),
            "write_mb": float(step.get("write_mb", 0) or 0),
        }
        guard = execute_guarded(
            source="civilization_workflow",
            action=step_id,
            params=guard_params,
            approval_token=str(step.get("approval_token", "")),
            executor=lambda: (True, "guardian_check_passed"),
        )
        if not guard.get("ok", False):
            state = "blocked"
            update_ticket_status(ticket_id, state)
            result = {
                "ticket_id": ticket_id,
                "workflow_id": workflow_id,
                "step_id": step_id,
                "state": state,
                "reason": guard.get("reason", "guardian_blocked"),
            }
            step_results.append(result)
            _log_action("workflow_blocked_by_guardian", result)
            return {
                "ticket_id": ticket_id,
                "workflow_id": workflow_id,
                "state": state,
                "step_results": step_results,
            }

        policy = enforce_workflow_step(workflow_id=workflow_id, step=step, ticket_id=ticket_id)
        if not policy["allowed"]:
            state = "blocked"
            update_ticket_status(ticket_id, state)
            result = {
                "ticket_id": ticket_id,
                "workflow_id": workflow_id,
                "step_id": step_id,
                "state": state,
                "reason": policy["reason"],
            }
            step_results.append(result)
            _log_action("workflow_blocked", result)
            return {
                "ticket_id": ticket_id,
                "workflow_id": workflow_id,
                "state": state,
                "step_results": step_results,
            }

        step_result = {
            "step_id": step_id,
            "state": "done",
            "executed_at": _now_iso8601(),
        }
        step_results.append(step_result)
        _log_action("workflow_step_done", {"ticket_id": ticket_id, "workflow_id": workflow_id, **step_result})

    state = "done"
    update_ticket_status(ticket_id, state)
    _log_action("workflow_done", {"ticket_id": ticket_id, "workflow_id": workflow_id, "state": state})
    return {
        "ticket_id": ticket_id,
        "workflow_id": workflow_id,
        "state": state,
        "step_results": step_results,
    }
