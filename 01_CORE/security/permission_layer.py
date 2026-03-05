from __future__ import annotations

from threading import RLock


class PermissionLayer:
  def __init__(self) -> None:
    self._lock = RLock()
    self._roles: dict[str, set[str]] = {
      "admin": {"read", "write", "execute", "network"},
      "operator": {"read", "write", "execute"},
      "agent": {"read", "execute"},
      "observer": {"read"},
    }

  def permission_management(self, role: str, permission: str) -> tuple[bool, str]:
    role_key = str(role or "").strip().lower()
    perm_key = str(permission or "").strip().lower()
    with self._lock:
      allowed = self._roles.get(role_key, set())
      if perm_key in allowed:
        return True, "permission_granted"
      return False, f"permission_denied:{role_key}:{perm_key}"

  def grant(self, role: str, permission: str) -> None:
    with self._lock:
      key = role.strip().lower()
      self._roles.setdefault(key, set()).add(permission.strip().lower())
