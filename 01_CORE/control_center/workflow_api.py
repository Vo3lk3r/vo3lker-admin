from __future__ import annotations

import datetime as dt
from pathlib import Path


def get_workflows(workspace_root: Path) -> dict:
  workflow_roots = [
    workspace_root / "01_CORE" / "workflow",
    workspace_root / "01_CORE" / "orchestrator",
    workspace_root / "01_CORE" / "pipelines",
  ]
  workflows: list[dict] = []
  for base in workflow_roots:
    if not base.exists():
      continue
    for item in sorted(base.iterdir()):
      if not item.is_dir() and item.suffix.lower() not in {".yaml", ".yml", ".json", ".ps1", ".py"}:
        continue
      try:
        modified = dt.datetime.fromtimestamp(item.stat().st_mtime, dt.UTC).isoformat()
      except OSError:
        modified = None
      workflows.append(
        {
          "name": item.name,
          "path": str(item.relative_to(workspace_root)),
          "last_update": modified,
          "status": "ready",
        }
      )
  return {"count": len(workflows), "workflows": workflows}


def get_task_queue(workspace_root: Path) -> dict:
  queue_dirs = [
    workspace_root / "00_INBOX",
    workspace_root / "_INBOX",
    workspace_root / "01_CORE" / "vo3lkr_runner_pack_BC_telemetry_trust_v1" / "tasks" / "inbox",
  ]
  queue_items: list[dict] = []
  for qd in queue_dirs:
    if not qd.exists():
      continue
    for item in sorted(qd.glob("*.yaml")):
      try:
        modified = dt.datetime.fromtimestamp(item.stat().st_mtime, dt.UTC).isoformat()
      except OSError:
        modified = None
      queue_items.append(
        {
          "task": item.name,
          "path": str(item.relative_to(workspace_root)),
          "state": "queued",
          "last_update": modified,
        }
      )
  return {"count": len(queue_items), "tasks": queue_items}
