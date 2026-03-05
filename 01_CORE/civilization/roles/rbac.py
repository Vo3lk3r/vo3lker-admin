from __future__ import annotations

from pathlib import Path
from typing import Any

from civilization.civ_common import ROOT, read_json

ROLES_FILE = ROOT / "01_CORE" / "civilization" / "roles" / "roles.json"
RISK_ORDER = {"low": 1, "medium": 2, "high": 3, "critical": 4}


def get_roles() -> list[dict[str, Any]]:
    data = read_json(ROLES_FILE, {"roles": []})
    roles = data.get("roles", []) if isinstance(data, dict) else []
    return roles if isinstance(roles, list) else []


def get_role(role_id: str) -> dict[str, Any] | None:
    for role in get_roles():
        if str(role.get("id", "")).lower() == role_id.lower():
            return role
    return None


def can_access_module(role_id: str, module: str) -> bool:
    role = get_role(role_id)
    if not role:
        return False
    modules = role.get("allowed_modules", [])
    if not isinstance(modules, list):
        return False
    return "*" in modules or module in modules


def can_perform_action(role_id: str, action: str) -> bool:
    role = get_role(role_id)
    if not role:
        return False
    actions = role.get("allowed_actions", [])
    if not isinstance(actions, list):
        return False
    return "*" in actions or action in actions


def within_risk_ceiling(role_id: str, requested_risk: str) -> bool:
    role = get_role(role_id)
    if not role:
        return False
    ceiling = str(role.get("risk_ceiling", "low")).lower()
    req = str(requested_risk or "low").lower()
    return RISK_ORDER.get(req, 1) <= RISK_ORDER.get(ceiling, 1)


def is_allowed(role_id: str, module: str, action: str, requested_risk: str) -> bool:
    return can_access_module(role_id, module) and can_perform_action(role_id, action) and within_risk_ceiling(role_id, requested_risk)
