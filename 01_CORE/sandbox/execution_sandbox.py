from __future__ import annotations

from pathlib import Path

from command_filter import filter_dangerous_commands
from filesystem_guard import control_filesystem_access
from network_guard import restrict_network_access
from permission_engine import manage_permissions


def isolate_code_execution(
  workspace_root: Path,
  role: str,
  command: str,
  target_path: Path,
  network_url: str,
) -> dict:
  permission = manage_permissions(role, "execute")
  cmd_check = filter_dangerous_commands(command)
  fs_check = control_filesystem_access(workspace_root, target_path, mode="execute")
  net_check = restrict_network_access(network_url)

  allowed = all(
    [
      permission.get("allowed", False),
      cmd_check.get("allowed", False),
      fs_check.get("allowed", False),
      net_check.get("allowed", False),
    ]
  )
  return {
    "allowed": allowed,
    "permission": permission,
    "command": cmd_check,
    "filesystem": fs_check,
    "network": net_check,
  }
