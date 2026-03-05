from __future__ import annotations

import subprocess


def run_code(language: str, code: str, timeout: int = 15) -> dict:
  lang = language.lower().strip()
  if lang != "python":
    return {"ok": False, "message": "only python supported in safe mode"}
  proc = subprocess.run(["python", "-c", code], capture_output=True, text=True, timeout=timeout)
  return {
    "ok": proc.returncode == 0,
    "returncode": proc.returncode,
    "stdout": proc.stdout[-4000:],
    "stderr": proc.stderr[-4000:],
  }
