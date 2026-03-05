from __future__ import annotations

import os
from pathlib import Path


def collect_system_metrics(workspace_root: Path) -> dict:
  core = workspace_root / "01_CORE"
  py_files = len(list(core.rglob("*.py"))) if core.exists() else 0
  log_files = len(list(workspace_root.rglob("*.log")))
  return {
    "cpu_count": os.cpu_count() or 0,
    "python_files": py_files,
    "log_files": log_files,
    "core_module_count": len([p for p in core.glob("*") if p.is_dir()]) if core.exists() else 0,
  }
