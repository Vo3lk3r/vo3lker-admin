from __future__ import annotations

from pathlib import Path


def control_filesystem_access(workspace_root: Path, target: Path, mode: str = "read") -> dict:
  resolved_root = workspace_root.resolve()
  resolved_target = target.resolve()
  allowed = False
  reason = "outside_workspace"
  try:
    resolved_target.relative_to(resolved_root)
    allowed = True
    reason = "allowed"
  except ValueError:
    allowed = False
  if mode not in {"read", "write", "execute"}:
    return {"allowed": False, "reason": "invalid_mode", "target": str(resolved_target)}
  return {"allowed": allowed, "reason": reason, "target": str(resolved_target), "mode": mode}
