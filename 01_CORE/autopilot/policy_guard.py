from __future__ import annotations

from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
APPROVAL_TOKEN = "APPROVE_DESTRUCTIVE_STEP"
ALLOWED_ACTIONS = {"healthcheck", "log_rotate", "backup", "system_scan"}
BLOCKED_KEYWORDS = {"del ", "rm ", "remove-item", "rmdir", "erase ", "curl ", "wget ", "invoke-webrequest"}


def _is_inside_root(path_value: str) -> bool:
    if not path_value:
        return True
    try:
        resolved = Path(path_value).resolve()
    except Exception:
        return False
    return resolved == ROOT or ROOT in resolved.parents


def _contains_blocked_keyword(command: str) -> bool:
    haystack = command.lower()
    return any(keyword in haystack for keyword in BLOCKED_KEYWORDS)


def validate_task(task: dict[str, Any]) -> tuple[bool, str]:
    action = str(task.get("type", "")).strip().lower()
    command = str(task.get("command", "")).strip()
    target_path = str(task.get("path", "")).strip()
    needs_network = bool(task.get("network", False))
    destructive = bool(task.get("destructive", False))
    token = str(task.get("token", ""))

    if action not in ALLOWED_ACTIONS:
        return False, "action_not_allowlisted"
    if needs_network:
        return False, "network_blocked"
    if command and _contains_blocked_keyword(command):
        return False, "delete_or_network_command_blocked"
    if not _is_inside_root(target_path):
        return False, "outside_sandbox_root"
    if destructive and token != APPROVAL_TOKEN:
        return False, "missing_destructive_token"

    return True, "allowed"
