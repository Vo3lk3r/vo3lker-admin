from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from audit_logger import AuditLogger
from command_filter import CommandFilter
from execution_sandbox import ExecutionSandbox
from filesystem_guard import FilesystemGuard
from network_policy import NetworkPolicy
from permission_layer import PermissionLayer
from resource_limits import ResourceLimits


@dataclass(slots=True)
class SandboxRequest:
  actor_role: str
  command: str
  target_path: str
  permission: str = "execute"
  network_url: str | None = None
  cpu_units: int = 1
  memory_mb: int = 128
  io_tokens: int = 100
  timeout_seconds: int = 30


class SandboxEngine:
  def __init__(self, root: str | Path) -> None:
    self.root = Path(root).resolve()
    self.audit = AuditLogger(self.root / "01_CORE" / "security" / "security.log")
    self.fs_guard = FilesystemGuard(self.root)
    self.cmd_filter = CommandFilter()
    self.net_policy = NetworkPolicy(allow_network=False, allowed_domains=[])
    self.resources = ResourceLimits()
    self.permissions = PermissionLayer()
    self.executor = ExecutionSandbox(self.root)

  def execute(self, request: SandboxRequest) -> dict[str, Any]:
    ok, reason = self.permissions.permission_management(request.actor_role, request.permission)
    if not ok:
      return self._deny("permission_denied", reason, request)

    ok, reason = self.fs_guard.filesystem_isolation(request.target_path)
    if not ok:
      return self._deny("filesystem_denied", reason, request)

    ok, reason = self.cmd_filter.command_filtering(request.command)
    if not ok:
      return self._deny("command_denied", reason, request)

    ok, reason = self.net_policy.network_policy_control(request.network_url)
    if not ok:
      return self._deny("network_denied", reason, request)

    ok, reason = self.resources.reserve(request.cpu_units, request.memory_mb, request.io_tokens)
    if not ok:
      return self._deny("resource_denied", reason, request)

    try:
      result = self.executor.sandbox_execution(request.command, timeout_seconds=request.timeout_seconds)
      payload = {"ok": bool(result.get("ok", False)), "status": "executed", "result": result}
      self.audit.log("sandbox_execution", {"request": self._request_to_dict(request), "result": payload})
      return payload
    finally:
      self.resources.release(request.cpu_units, request.memory_mb, request.io_tokens)

  def _deny(self, status: str, reason: str, request: SandboxRequest) -> dict[str, Any]:
    payload = {"ok": False, "status": status, "reason": reason}
    self.audit.log("sandbox_denied", {"request": self._request_to_dict(request), "result": payload})
    return payload

  def _request_to_dict(self, req: SandboxRequest) -> dict[str, Any]:
    return {
      "actor_role": req.actor_role,
      "command": req.command,
      "target_path": req.target_path,
      "permission": req.permission,
      "network_url": req.network_url,
      "cpu_units": req.cpu_units,
      "memory_mb": req.memory_mb,
      "io_tokens": req.io_tokens,
      "timeout_seconds": req.timeout_seconds,
    }


def main() -> int:
  root = Path(__file__).resolve().parents[2]
  engine = SandboxEngine(root)
  request = SandboxRequest(
    actor_role="admin",
    command="Write-Output 'sandbox-ok'",
    target_path=str(root / "01_CORE"),
    permission="execute",
  )
  result = engine.execute(request)
  print(result.get("status", "unknown"))
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
