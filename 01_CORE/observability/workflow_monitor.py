from __future__ import annotations

from pathlib import Path


def trace_workflows(workspace_root: Path) -> dict:
  candidates = [
    workspace_root / "01_CORE" / "workflow",
    workspace_root / "01_CORE" / "orchestrator",
    workspace_root / "01_CORE" / "task_queue",
  ]
  existing = [p for p in candidates if p.exists()]
  py_count = sum(len(list(p.rglob("*.py"))) for p in existing)
  return {"workflow_components": len(existing), "workflow_python_files": py_count}
