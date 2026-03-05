from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any
from uuid import uuid4


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class AgentIdentity:
  agent_id: str
  name: str
  role: str
  capabilities: set[str] = field(default_factory=set)
  metadata: dict[str, Any] = field(default_factory=dict)
  status: str = "active"
  created_at: str = field(default_factory=_utc_now_iso)
  updated_at: str = field(default_factory=_utc_now_iso)

  def to_dict(self) -> dict[str, Any]:
    data = asdict(self)
    data["capabilities"] = sorted(self.capabilities)
    return data


class IdentityManager:
  def __init__(self) -> None:
    self._lock = RLock()
    self._identities: dict[str, AgentIdentity] = {}

  def create_identity(
    self,
    name: str,
    role: str,
    capabilities: set[str] | None = None,
    metadata: dict[str, Any] | None = None,
    agent_id: str | None = None,
  ) -> AgentIdentity:
    if not name.strip():
      raise ValueError("Agent name must not be empty.")
    if not role.strip():
      raise ValueError("Agent role must not be empty.")

    record = AgentIdentity(
      agent_id=agent_id or f"agent-{uuid4()}",
      name=name.strip(),
      role=role.strip(),
      capabilities=set(capabilities or set()),
      metadata=dict(metadata or {}),
    )

    with self._lock:
      if record.agent_id in self._identities:
        raise ValueError(f"Agent id already exists: {record.agent_id}")
      self._identities[record.agent_id] = record
    return record

  def get_identity(self, agent_id: str) -> AgentIdentity:
    with self._lock:
      try:
        return self._identities[agent_id]
      except KeyError as exc:
        raise KeyError(f"Unknown agent id: {agent_id}") from exc

  def update_identity(
    self,
    agent_id: str,
    role: str | None = None,
    capabilities: set[str] | None = None,
    metadata: dict[str, Any] | None = None,
    status: str | None = None,
  ) -> AgentIdentity:
    with self._lock:
      identity = self.get_identity(agent_id)
      if role is not None:
        if not role.strip():
          raise ValueError("Role must not be empty.")
        identity.role = role.strip()
      if capabilities is not None:
        identity.capabilities = set(capabilities)
      if metadata is not None:
        identity.metadata = dict(metadata)
      if status is not None:
        identity.status = status
      identity.updated_at = _utc_now_iso()
      return identity

  def deactivate_identity(self, agent_id: str) -> AgentIdentity:
    return self.update_identity(agent_id=agent_id, status="inactive")

  def list_identities(self, status: str | None = None) -> list[AgentIdentity]:
    with self._lock:
      values = list(self._identities.values())
      if status is None:
        return values
      return [item for item in values if item.status == status]
