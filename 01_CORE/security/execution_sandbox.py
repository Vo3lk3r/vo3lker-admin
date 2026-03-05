from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any


class ExecutionSandbox:
  def __init__(self, workspace_root: str | Path) -> None:
    self.workspace_root = Path(workspace_root).resolve()

  def sandbox_execution(self, command: str, timeout_seconds: int = 30) -> dict[str, Any]:
    if not command.strip():
      return {"ok": False, "error": "empty_command"}
    run = subprocess.run(
      ["pwsh", "-NoProfile", "-Command", command],
      cwd=str(self.workspace_root),
      capture_output=True,
      text=True,
      timeout=timeout_seconds,
      check=False,
    )
    return {
      "ok": run.returncode == 0,
      "exit_code": run.returncode,
      "stdout": (run.stdout or "")[-3000:],
      "stderr": (run.stderr or "")[-3000:],
    }
