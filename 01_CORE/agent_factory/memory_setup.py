from __future__ import annotations

import json
from pathlib import Path


def setup_memory(agent_name: str, memory_root: Path) -> dict:
  memory_root.mkdir(parents=True, exist_ok=True)
  memory_path = memory_root / f"{agent_name}_memory.json"
  payload = {
    "agent": agent_name,
    "short_term": [],
    "long_term": {"facts": [], "preferences": [], "history": []},
  }
  memory_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
  return {"memory_path": str(memory_path), "initialized": True}
