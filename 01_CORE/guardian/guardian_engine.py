from __future__ import annotations

import fnmatch
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from .path_guard import validate_path_against_root
except ImportError:  # pragma: no cover - direct script execution fallback
    from path_guard import validate_path_against_root

ROOT = Path(__file__).resolve().parents[2]
POLICY_FILE = ROOT / "01_CORE" / "guardian" / "guardian_policy.json"
ALLOWLIST_FILE = ROOT / "01_CORE" / "guardian" / "action_allowlist.json"
VIOLATIONS_FILE = ROOT / "01_CORE" / "guardian" / "violations.json"
AUDIT_LOG_FILE = ROOT / "01_CORE" / "guardian" / "logs" / "guardian.log"
SECRET_KEYS = {"password", "secret", "token", "api_key", "key", "private_key"}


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


def _sanitize(value: Any) -> Any:
    if isinstance(value, dict):
        redacted: dict[str, Any] = {}
        for key, item in value.items():
            if str(key).lower() in SECRET_KEYS:
                redacted[str(key)] = "[REDACTED]"
            else:
                redacted[str(key)] = _sanitize(item)
        return redacted
    if isinstance(value, list):
        return [_sanitize(item) for item in value]
    return value


def _load_policy() -> dict[str, Any]:
    policy = _read_json(POLICY_FILE, {})
    if not isinstance(policy, dict):
        raise ValueError("guardian_policy.json must be a JSON object")
    return policy


def _load_allowlist() -> set[str]:
    raw = _read_json(ALLOWLIST_FILE, {"actions": []})
    actions = raw.get("actions", []) if isinstance(raw, dict) else []
    if not isinstance(actions, list):
        return set()
    return {str(action).strip().lower() for action in actions if str(action).strip()}


def _append_audit(entry: dict[str, Any]) -> None:
    AUDIT_LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with AUDIT_LOG_FILE.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=True) + "\n")


def audit_log(event: dict[str, Any]) -> None:
    audit_event = {
        "time": _now_iso8601(),
        "kind": "audit",
        "event": _sanitize(event),
    }
    _append_audit(audit_event)


def record_violation(event: dict[str, Any]) -> None:
    violations = _read_json(VIOLATIONS_FILE, [])
    if not isinstance(violations, list):
        violations = []
    row = {"time": _now_iso8601(), **_sanitize(event)}
    violations.append(row)
    _write_json(VIOLATIONS_FILE, violations[-5000:])
    _append_audit({"time": _now_iso8601(), "kind": "violation", "event": row})


def record_agent_sandbox_violation(agent_id: str, path: str, reason: str) -> None:
    event = {
        "source": "agent_sandbox",
        "decision": "block",
        "agent_id": str(agent_id),
        "path": str(path),
        "reason": str(reason),
    }
    record_violation(event)


def _matches_protected(path_value: str, protected_patterns: list[str], sandbox_root: str) -> bool:
    candidate = Path(path_value)
    if not candidate.is_absolute():
        candidate = Path(sandbox_root) / candidate
    rel_text = str(candidate.resolve(strict=False)).lower().replace("/", "\\")
    root_text = str(Path(sandbox_root).resolve(strict=False)).lower().replace("/", "\\")
    relative = rel_text.replace(root_text + "\\", "")

    for pattern in protected_patterns:
        p = str(pattern).lower().replace("/", "\\")
        if "*" in p and fnmatch.fnmatch(relative, p):
            return True
        if relative == p or relative.startswith(p + "\\"):
            return True
    return False


def validate_path(path: str) -> dict[str, Any]:
    policy = _load_policy()
    sandbox_root = str(policy.get("sandbox_root", str(ROOT)))
    result = validate_path_against_root(path, sandbox_root)

    if not result.get("allowed", False):
        event = {"decision": "block", "reason": result.get("reason", "path_blocked"), "path": path}
        record_violation(event)
        return {"allowed": False, "reason": event["reason"]}

    protected_patterns = policy.get("protected_paths", [])
    if isinstance(protected_patterns, list) and _matches_protected(path, protected_patterns, sandbox_root):
        event = {"decision": "block", "reason": "protected_path_blocked", "path": path}
        record_violation(event)
        return {"allowed": False, "reason": "protected_path_blocked"}

    audit_log({"decision": "allow", "reason": "path_allowed", "path": path})
    return {"allowed": True, "reason": "path_allowed"}


def _contains_deny_pattern(command: str, deny_patterns: list[str]) -> bool:
    low = command.lower()
    return any(pattern.lower() in low for pattern in deny_patterns)


def validate_action(action: str, params: dict[str, Any] | None, approval_token: str) -> dict[str, Any]:
    params = params or {}
    policy = _load_policy()
    action_name = str(action).strip().lower()
    quarantine_enabled = bool(policy.get("quarantine_enabled", False))
    quarantine_reason = str(policy.get("quarantine_reason", "quarantine_mode"))
    quarantine_allowlist_raw = policy.get("quarantine_allowlist", [])
    quarantine_allowlist = {
        str(item).strip().lower()
        for item in (quarantine_allowlist_raw if isinstance(quarantine_allowlist_raw, list) else [])
        if str(item).strip()
    }

    if quarantine_enabled:
        if action_name not in quarantine_allowlist:
            event = {
                "decision": "block",
                "reason": "quarantine_action_blocked",
                "action": action_name,
                "quarantine_reason": quarantine_reason,
            }
            record_violation(event)
            return {"allowed": False, "reason": "quarantine_action_blocked"}

        if bool(params.get("destructive", False)):
            event = {
                "decision": "block",
                "reason": "quarantine_destructive_blocked",
                "action": action_name,
                "quarantine_reason": quarantine_reason,
            }
            record_violation(event)
            return {"allowed": False, "reason": "quarantine_destructive_blocked"}
    else:
        allowlist = _load_allowlist()
        if action_name not in allowlist:
            event = {"decision": "block", "reason": "action_not_allowlisted", "action": action_name}
            record_violation(event)
            return {"allowed": False, "reason": "action_not_allowlisted"}

    if policy.get("network_default", "off") == "off" and bool(params.get("network", False)):
        event = {"decision": "block", "reason": "network_off_policy", "action": action_name}
        record_violation(event)
        return {"allowed": False, "reason": "network_off_policy"}

    destructive = bool(params.get("destructive", False))
    if (not quarantine_enabled) and policy.get("destructive_default", "blocked") == "blocked" and destructive:
        required_token = str(policy.get("approval_token", "APPROVE_DESTRUCTIVE_STEP"))
        if approval_token != required_token:
            event = {"decision": "block", "reason": "missing_destructive_token", "action": action_name}
            record_violation(event)
            return {"allowed": False, "reason": "missing_destructive_token"}

    deny_patterns = policy.get("deny_patterns", [])
    if isinstance(deny_patterns, list):
        command_text = str(params.get("command", ""))
        if command_text and _contains_deny_pattern(command_text, deny_patterns):
            event = {"decision": "block", "reason": "deny_pattern_matched", "action": action_name}
            record_violation(event)
            return {"allowed": False, "reason": "deny_pattern_matched"}

    write_mb = float(params.get("write_mb", 0) or 0)
    max_write_mb = float(policy.get("max_write_mb", 25))
    if write_mb > max_write_mb:
        event = {"decision": "block", "reason": "max_write_exceeded", "action": action_name, "write_mb": write_mb}
        record_violation(event)
        return {"allowed": False, "reason": "max_write_exceeded"}

    path_value = params.get("path")
    if isinstance(path_value, str) and path_value.strip():
        path_result = validate_path(path_value)
        if not path_result.get("allowed", False):
            return path_result

    audit_log({"decision": "allow", "reason": "action_allowed", "action": action_name, "params": params})
    return {"allowed": True, "reason": "action_allowed"}
