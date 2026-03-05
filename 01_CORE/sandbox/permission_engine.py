from __future__ import annotations


ROLE_PERMISSIONS = {
  "planner": {"read", "analyze"},
  "executor": {"read", "write", "execute"},
  "verifier": {"read", "analyze", "validate"},
  "governor": {"read", "analyze", "approve"},
}


def manage_permissions(role: str, action: str) -> dict:
  allowed_actions = ROLE_PERMISSIONS.get(role, {"read"})
  allowed = action in allowed_actions
  return {
    "allowed": allowed,
    "role": role,
    "action": action,
    "allowed_actions": sorted(allowed_actions),
  }
