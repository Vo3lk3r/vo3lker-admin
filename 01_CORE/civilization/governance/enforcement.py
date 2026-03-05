from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
POLICY_FILE = ROOT / "01_CORE" / "civilization" / "governance" / "policy_catalog.json"
LOG_FILE = ROOT / "01_CORE" / "civilization" / "scripts" / "civilization_actions.log.jsonl"
VIOLATIONS_FILE = ROOT / "01_CORE" / "civilization" / "governance" / "violations.jsonl"
AUDIT_LOG_FILE = ROOT / "01_CORE" / "civilization" / "audits" / "audit_log.jsonl"


def _now_iso8601() -> str:
    return datetime.now(timezone.utc).isoformat()


def _ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    _ensure_parent(path)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def _log_action(event: str, payload: dict[str, Any]) -> None:
    entry = {"ts": _now_iso8601(), "component": "governance", "event": event, "payload": payload}
    _append_jsonl(LOG_FILE, entry)


def _load_policy_catalog() -> dict[str, Any]:
    catalog = _read_json(POLICY_FILE, {})
    if not isinstance(catalog, dict):
        raise ValueError("policy_catalog.json must contain a JSON object")
    return catalog


def _log_violation(workflow_id: str, step_id: str, reason: str, step: dict[str, Any]) -> None:
    violation = {
        "ts": _now_iso8601(),
        "workflow_id": workflow_id,
        "step_id": step_id,
        "reason": reason,
        "step": step,
    }
    _append_jsonl(VIOLATIONS_FILE, violation)
    _log_action("policy_violation", violation)


def _write_audit_entry(ticket_id: str, workflow_id: str, step_id: str, decision: str) -> None:
    entry = {
        "time": _now_iso8601(),
        "ticket_id": ticket_id,
        "workflow_id": workflow_id,
        "step_id": step_id,
        "decision": decision,
    }
    _append_jsonl(AUDIT_LOG_FILE, entry)
    _log_action("audit_write", entry)


def enforce_workflow_step(workflow_id: str, step: dict[str, Any], ticket_id: str = "") -> dict[str, Any]:
    catalog = _load_policy_catalog()
    action = str(step.get("id", ""))

    if bool(catalog.get("sandbox_root_only", True)):
        target = str(step.get("target_path", "")).strip()
        if target:
            resolved = Path(target).resolve()
            if resolved != ROOT and ROOT not in resolved.parents:
                _log_violation(workflow_id, action, "sandbox_root_only", step)
                _write_audit_entry(ticket_id, workflow_id, action, "block")
                return {"allowed": False, "reason": "sandbox_root_only"}

    if bool(catalog.get("network_off", True)) and bool(step.get("network", False)):
        _log_violation(workflow_id, action, "network_off", step)
        _write_audit_entry(ticket_id, workflow_id, action, "block")
        return {"allowed": False, "reason": "network_off"}

    if bool(catalog.get("destructive_blocked", True)) and bool(step.get("destructive", False)):
        _log_violation(workflow_id, action, "destructive_blocked", step)
        _write_audit_entry(ticket_id, workflow_id, action, "block")
        return {"allowed": False, "reason": "destructive_blocked"}

    if bool(catalog.get("allowlist_actions", True)):
        safe_actions = catalog.get("safe_actions", [])
        if not isinstance(safe_actions, list) or action not in safe_actions:
            _log_violation(workflow_id, action, "allowlist_actions", step)
            _write_audit_entry(ticket_id, workflow_id, action, "block")
            return {"allowed": False, "reason": "allowlist_actions"}

    _write_audit_entry(ticket_id, workflow_id, action, "allow")
    _log_action("policy_pass", {"workflow_id": workflow_id, "step_id": action})
    return {"allowed": True, "reason": "allowed"}
