from __future__ import annotations

from pathlib import Path


def coordinate_operations(workspace_root: Path) -> dict:
  core = workspace_root / "01_CORE"
  modules = [p.name for p in core.glob("*") if p.is_dir()]
  critical = [m for m in modules if m in {"control_center", "agent_factory", "knowledge_network", "growth_engine", "revenue_engine"}]
  return {"module_count": len(modules), "critical_modules_online": len(critical), "critical_modules": sorted(critical)}
