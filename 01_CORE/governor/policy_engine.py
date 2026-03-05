from __future__ import annotations

from dataclasses import dataclass, field
from threading import RLock


@dataclass(slots=True)
class Policy:
  policy_id: str
  description: str
  enabled: bool = True
  max_risk: float = 0.8
  requires_approval: bool = False
  tags: set[str] = field(default_factory=set)


class PolicyEngine:
  def __init__(self) -> None:
    self._lock = RLock()
    self._policies: dict[str, Policy] = {}

  def define_system_policies(self, policies: list[Policy]) -> list[Policy]:
    with self._lock:
      for row in policies:
        self._policies[row.policy_id] = row
      return list(self._policies.values())

  def enforce_security_rules(self, action_tag: str, risk_score: float) -> tuple[bool, str]:
    with self._lock:
      applicable = [p for p in self._policies.values() if p.enabled and (not p.tags or action_tag in p.tags)]
      for policy in applicable:
        if risk_score > policy.max_risk:
          return False, f"blocked_by_policy:{policy.policy_id}"
      return True, "policy_allow"

  def list_policies(self) -> list[Policy]:
    with self._lock:
      return list(self._policies.values())
