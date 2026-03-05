from __future__ import annotations

import datetime as dt
from pathlib import Path


def _agent_dirs(root: Path) -> list[Path]:
  candidates = [
    root / "agents",
    root / "01_CORE" / "agents",
    root / "01_CORE" / "agent_runtime",
    root / "01_CORE" / "agent_registry",
  ]
  return [p for p in candidates if p.exists() and p.is_dir()]


def get_agent_status(workspace_root: Path) -> dict:
  items: list[dict] = []
  for base in _agent_dirs(workspace_root):
    for entry in sorted(base.iterdir()):
      if not entry.is_dir():
        continue
      try:
        stamp = dt.datetime.fromtimestamp(entry.stat().st_mtime, dt.UTC).isoformat()
      except OSError:
        stamp = None
      items.append(
        {
          "agent": entry.name,
          "state": "active" if stamp else "unknown",
          "source": str(base.relative_to(workspace_root)),
          "last_update": stamp,
        }
      )
  return {"count": len(items), "agents": items}
