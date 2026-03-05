from __future__ import annotations

from pathlib import Path
from typing import Any

from agent_registry import AgentRegistry


class AgentRegistryAPI:
  def __init__(self, root: str | Path) -> None:
    root_path = Path(root).resolve()
    base = root_path / "01_CORE" / "agent_registry"
    self.registry = AgentRegistry(
      db_path=base / "agent_registry_db.json",
      log_path=base / "registry.log",
    )

  def register_agent(
    self,
    agent_id: str,
    name: str,
    role: str,
    capabilities: list[str] | None = None,
    metadata: dict[str, Any] | None = None,
  ) -> dict[str, Any]:
    record = self.registry.register_agent(
      agent_id=agent_id,
      name=name,
      role=role,
      capabilities=capabilities,
      metadata=metadata,
    )
    return {
      "ok": True,
      "agent": self._record_to_dict(record),
    }

  def discover_agent(self, capability: str) -> dict[str, Any]:
    rows = self.registry.discover_agent(capability)
    return {
      "ok": True,
      "capability": capability,
      "count": len(rows),
      "agents": [self._record_to_dict(x) for x in rows],
    }

  def list_agents(self) -> dict[str, Any]:
    rows = self.registry.list_agents()
    return {
      "ok": True,
      "count": len(rows),
      "agents": [self._record_to_dict(x) for x in rows],
    }

  def update_status(self, agent_id: str, status: str) -> dict[str, Any]:
    row = self.registry.update_status(agent_id, status)
    return {
      "ok": True,
      "agent": self._record_to_dict(row),
    }

  def _record_to_dict(self, record) -> dict[str, Any]:
    return {
      "agent_id": record.agent_id,
      "name": record.name,
      "role": record.role,
      "capabilities": list(record.capabilities),
      "status": record.status,
      "metadata": dict(record.metadata),
      "created_at": record.created_at,
      "updated_at": record.updated_at,
    }
