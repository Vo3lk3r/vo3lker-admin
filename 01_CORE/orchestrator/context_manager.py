from __future__ import annotations

from pathlib import Path


def build_context(workspace_root: Path, parsed_request: dict) -> dict:
  core = workspace_root / "01_CORE"
  modules = [p.name for p in core.glob("*") if p.is_dir()] if core.exists() else []
  return {
    "request_intent": parsed_request.get("intent", "general"),
    "workspace_root": str(workspace_root),
    "core_module_count": len(modules),
    "sample_modules": sorted(modules)[:12],
  }
