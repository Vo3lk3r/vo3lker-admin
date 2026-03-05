from __future__ import annotations

import subprocess


BLOCKED = ("rm -rf", "del /f", "format ", "shutdown", "git reset --hard")


def run_shell_commands(command: str, timeout: int = 20) -> dict:
  cmd = command.strip()
  low = cmd.lower()
  if any(x in low for x in BLOCKED):
    return {"ok": False, "blocked": True, "message": "command blocked by policy"}
  proc = subprocess.run(cmd, capture_output=True, text=True, shell=True, timeout=timeout)  # noqa: S602
  return {
    "ok": proc.returncode == 0,
    "returncode": proc.returncode,
    "stdout": proc.stdout[-4000:],
    "stderr": proc.stderr[-4000:],
  }
