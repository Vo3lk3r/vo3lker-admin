from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any


class TerminalTool:
  def __init__(self, root: str | Path) -> None:
    self.root = Path(root).resolve()

  def run_terminal_commands(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
    if action.strip().lower() != "run":
      raise ValueError("TerminalTool supports only action 'run'.")
    command = str(payload.get("command", "")).strip()
    if not command:
      raise ValueError("Missing terminal command.")
    timeout = int(payload.get("timeout_seconds", 30))
    run = subprocess.run(
      ["pwsh", "-NoProfile", "-Command", command],
      cwd=str(self.root),
      capture_output=True,
      text=True,
      timeout=timeout,
      check=False,
    )
    return {
      "exit_code": run.returncode,
      "stdout": (run.stdout or "")[-3000:],
      "stderr": (run.stderr or "")[-3000:],
      "ok": run.returncode == 0,
    }
