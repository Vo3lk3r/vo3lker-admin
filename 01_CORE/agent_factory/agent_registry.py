from __future__ import annotations

import json
from pathlib import Path


def register_agent(registry_path: Path, agent_record: dict) -> dict:
  registry_path.parent.mkdir(parents=True, exist_ok=True)
  if registry_path.exists():
    data = json.loads(registry_path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
      data = []
  else:
    data = []
  data.append(agent_record)
  registry_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
  return {"registered": True, "registry_path": str(registry_path), "count": len(data)}
