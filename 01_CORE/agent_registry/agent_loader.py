from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from agent_registry import AgentRegistry


class AgentLoader:
  def __init__(self, root: str | Path) -> None:
    self.root = Path(root).resolve()
    base = self.root / "01_CORE" / "agent_registry"
    self.registry = AgentRegistry(
      db_path=base / "agent_registry_db.json",
      log_path=base / "registry.log",
    )

  def load_agents(self) -> list[dict[str, Any]]:
    seed_candidates = [
      self.root / "01_CORE" / "agent_registry" / "registry.json",
      self.root / "01_CORE" / "agent_registry" / "status.json",
    ]
    loaded: list[dict[str, Any]] = []
    for path in seed_candidates:
      if not path.exists():
        continue
      seed = self._read_json(path)
      loaded.extend(self._load_from_seed(seed))
    return loaded

  def _load_from_seed(self, seed: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    if isinstance(seed.get("agents"), list):
      rows = [x for x in seed.get("agents", []) if isinstance(x, dict)]
    elif isinstance(seed.get("agents"), dict):
      for agent_id, data in seed.get("agents", {}).items():
        if isinstance(data, dict):
          rows.append({"agent_id": agent_id, **data})

    loaded: list[dict[str, Any]] = []
    for row in rows:
      agent_id = str(row.get("agent_id", "")).strip()
      if not agent_id:
        continue
      payload = {
        "agent_id": agent_id,
        "name": str(row.get("name", agent_id)),
        "role": str(row.get("role", "worker")),
        "capabilities": [str(x) for x in row.get("capabilities", [])],
        "metadata": {
          "source": "agent_loader",
          "seed_status": row.get("status", "unknown"),
        },
      }
      try:
        record = self.registry.register_agent(**payload)
      except ValueError:
        record = next((x for x in self.registry.list_agents() if x.agent_id == agent_id), None)
      if record is None:
        continue
      if row.get("status"):
        self.registry.update_status(agent_id, str(row.get("status")))
      loaded.append(
        {
          "agent_id": record.agent_id,
          "name": record.name,
          "role": record.role,
          "capabilities": list(record.capabilities),
          "status": row.get("status", record.status),
        }
      )
    return loaded

  def _read_json(self, path: Path) -> dict[str, Any]:
    try:
      data = json.loads(path.read_text(encoding="utf-8"))
      return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
      return {}
