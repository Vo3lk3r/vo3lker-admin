from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class Capability:
  name: str
  version: str
  description: str
  tags: set[str] = field(default_factory=set)
  reliability_score: float = 0.5
  last_verified_at: str | None = None

  @property
  def key(self) -> str:
    return f"{self.name}@{self.version}"


class CapabilityRegistry:
  def __init__(self) -> None:
    self._lock = RLock()
    self._agent_caps: dict[str, dict[str, Capability]] = {}

  def register_capability(self, agent_id: str, capability: Capability) -> Capability:
    if not agent_id.strip():
      raise ValueError("Agent id is required.")
    if not capability.name.strip() or not capability.version.strip():
      raise ValueError("Capability name and version are required.")
    if capability.reliability_score < 0 or capability.reliability_score > 1:
      raise ValueError("Reliability score must be between 0 and 1.")

    with self._lock:
      bucket = self._agent_caps.setdefault(agent_id.strip(), {})
      bucket[capability.key] = capability
    return capability

  def get_agent_capabilities(self, agent_id: str) -> list[Capability]:
    with self._lock:
      return list(self._agent_caps.get(agent_id, {}).values())

  def find_agents_with_capability(
    self,
    capability_name: str,
    min_reliability: float = 0.0,
  ) -> list[str]:
    if min_reliability < 0 or min_reliability > 1:
      raise ValueError("min_reliability must be between 0 and 1.")
    with self._lock:
      result: list[str] = []
      for agent_id, caps in self._agent_caps.items():
        if any(
          cap.name == capability_name and cap.reliability_score >= min_reliability
          for cap in caps.values()
        ):
          result.append(agent_id)
      return result

  def update_reliability(self, agent_id: str, capability_key: str, score: float) -> Capability:
    if score < 0 or score > 1:
      raise ValueError("Score must be between 0 and 1.")
    with self._lock:
      capability = self._agent_caps.get(agent_id, {}).get(capability_key)
      if capability is None:
        raise KeyError(f"Unknown capability for {agent_id}: {capability_key}")
      capability.reliability_score = score
      capability.last_verified_at = _utc_now_iso()
      return capability
