from __future__ import annotations

from pathlib import Path


def monitor_agents(workspace_root: Path) -> dict:
  candidates = [
    workspace_root / "01_CORE" / "agents",
    workspace_root / "01_CORE" / "agent_runtime",
    workspace_root / "01_CORE" / "agent_factory",
  ]
  modules = [p for p in candidates if p.exists()]
  return {"agent_modules_detected": len(modules), "paths": [str(p) for p in modules]}
