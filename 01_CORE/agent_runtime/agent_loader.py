from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class AgentLoader:
  def __init__(self, root: str | Path) -> None:
    self.root = Path(root).resolve()
    self.sources = [
      self.root / "01_CORE" / "agent_runtime" / "agent_manager" / "agents.json",
      self.root / "01_CORE" / "agent_registry" / "agent_registry_db.json",
      self.root / "01_CORE" / "agent_registry" / "registry.json",
    ]

  def load_agents(self) -> list[dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for path in self.sources:
      if not path.exists():
        continue
      data = self._read_json(path)
      for row in self._rows(data):
        agent_id = str(row.get("agent_id", row.get("id", ""))).strip()
        if not agent_id:
          continue
        out[agent_id] = {
          "agent_id": agent_id,
          "name": str(row.get("name", agent_id)),
          "role": str(row.get("role", "worker")),
          "capabilities": [str(x) for x in row.get("capabilities", [])],
          "status": str(row.get("status", "loaded")),
          "source": str(path),
        }
    return list(out.values())

  def _read_json(self, path: Path) -> dict[str, Any]:
    try:
      obj = json.loads(path.read_text(encoding="utf-8"))
      return obj if isinstance(obj, dict) else {}
    except json.JSONDecodeError:
      return {}

  def _rows(self, data: dict[str, Any]) -> list[dict[str, Any]]:
    if isinstance(data.get("agents"), list):
      return [x for x in data["agents"] if isinstance(x, dict)]
    if isinstance(data.get("agents"), dict):
      return [{"agent_id": k, **v} for k, v in data["agents"].items() if isinstance(v, dict)]
    return []
