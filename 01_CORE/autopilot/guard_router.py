from __future__ import annotations

from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
APPROVAL_TOKEN = "APPROVE_DESTRUCTIVE_STEP"
ALLOWED_TASK_TYPES = {
    "healthcheck",
    "repo_guardian_preflight",
    "dashboard_start",
    "self_test",
    "queue_worker_once",
    "system_scan",
    "backup",
    "status_snapshot",
    "workflow_evidence",
    "ticket_evidence",
    "incident_evidence",
}


def _is_inside_root(path_value: str) -> bool:
    if not path_value:
        return True
    try:
        resolved = Path(path_value).resolve(strict=False)
    except Exception:
        return False
    return resolved == ROOT or ROOT in resolved.parents


def evaluate_task(task: dict[str, Any]) -> dict[str, Any]:
    task_type = str(task.get("task_type", "")).strip().lower()
    payload = task.get("payload", {})
    if not isinstance(payload, dict):
        payload = {}

    risk_level = str(task.get("risk_level", "low")).strip().lower() or "low"
    requires_approval = bool(task.get("requires_approval", False))
    approval_token = str(payload.get("approval_token", "")).strip()
    needs_network = bool(payload.get("network", False))

    root_paths = []
    for candidate in (
        payload.get("target_path"),
        payload.get("path"),
        payload.get("workspace_root"),
    ):
        if isinstance(candidate, str) and candidate.strip():
            root_paths.append(candidate.strip())

    decision = {
        "approved": False,
        "decision": "deny",
        "reason": "",
        "policy_rules_hit": [],
        "required_token": APPROVAL_TOKEN if requires_approval or risk_level == "destructive" else "",
    }

    if task_type not in ALLOWED_TASK_TYPES:
        decision["reason"] = "task_type_not_allowlisted"
        decision["policy_rules_hit"].append("allowlist")
        return decision

    if needs_network:
        decision["reason"] = "network_blocked"
        decision["policy_rules_hit"].append("network_off_by_default")
        return decision

    for path_value in root_paths:
        if not _is_inside_root(path_value):
            decision["reason"] = "outside_workspace_root"
            decision["policy_rules_hit"].append("sandbox_root")
            return decision

    if requires_approval or risk_level == "destructive":
        if approval_token != APPROVAL_TOKEN:
            decision["decision"] = "require_approval"
            decision["reason"] = "approval_token_required"
            decision["policy_rules_hit"].append("approval_gate")
            return decision

    decision["approved"] = True
    decision["decision"] = "allow"
    decision["reason"] = "allowed"
    decision["policy_rules_hit"].append("allowlist")
    return decision
