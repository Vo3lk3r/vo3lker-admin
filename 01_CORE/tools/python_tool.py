from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any


class PythonTool:
  def __init__(self, root: str | Path) -> None:
    self.root = Path(root).resolve()

  def execute_code(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
    if action.strip().lower() != "run":
      raise ValueError("PythonTool supports only action 'run'.")
    code = str(payload.get("code", "")).strip()
    if not code:
      raise ValueError("Missing Python code input.")
    timeout = int(payload.get("timeout_seconds", 30))
    run = subprocess.run(
      ["python", "-c", code],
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
