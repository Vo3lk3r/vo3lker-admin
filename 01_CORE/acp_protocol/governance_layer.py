from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class PolicyRule:
  rule_id: str
  name: str
  description: str
  action_pattern: str = ".*"
  max_risk_level: int = 10
  requires_approval: bool = False
  enabled: bool = True


@dataclass(slots=True)
class GovernanceDecision:
  allowed: bool
  reasons: list[str] = field(default_factory=list)
  matched_rules: list[str] = field(default_factory=list)
  requires_approval: bool = False
  evaluated_at: str = field(default_factory=_utc_now_iso)


class GovernanceLayer:
  def __init__(self) -> None:
    self._lock = RLock()
    self._rules: dict[str, PolicyRule] = {}

  def add_rule(self, rule: PolicyRule) -> PolicyRule:
    if not rule.rule_id.strip():
      raise ValueError("Rule id is required.")
    with self._lock:
      self._rules[rule.rule_id] = rule
      return rule

  def remove_rule(self, rule_id: str) -> None:
    with self._lock:
      self._rules.pop(rule_id, None)

  def list_rules(self) -> list[PolicyRule]:
    with self._lock:
      return list(self._rules.values())

  def evaluate_action(
    self,
    action: str,
    risk_level: int,
    actor_id: str | None = None,
  ) -> GovernanceDecision:
    if risk_level < 0 or risk_level > 10:
      raise ValueError("Risk level must be between 0 and 10.")

    decision = GovernanceDecision(allowed=True)
    with self._lock:
      for rule in self._rules.values():
        if not rule.enabled:
          continue
        if not re.search(rule.action_pattern, action):
          continue
        decision.matched_rules.append(rule.rule_id)
        if risk_level > rule.max_risk_level:
          decision.allowed = False
          decision.reasons.append(
            f"Rule {rule.rule_id} blocked action; risk {risk_level} exceeds {rule.max_risk_level}."
          )
        if rule.requires_approval:
          decision.requires_approval = True
          decision.reasons.append(f"Rule {rule.rule_id} requires approval.")

    if actor_id:
      decision.reasons.append(f"Evaluated for actor: {actor_id}")
    if not decision.matched_rules:
      decision.reasons.append("No policy rules matched; default allow.")
    return decision

  def install_default_rules(self) -> None:
    defaults = [
      PolicyRule(
        rule_id="deny-destructive-high-risk",
        name="Deny high risk destructive ops",
        description="Destructive operations with high risk are blocked.",
        action_pattern=r"\b(delete|destroy|format|wipe|reset)\b",
        max_risk_level=4,
        requires_approval=True,
      ),
      PolicyRule(
        rule_id="approval-network",
        name="Approval for network operations",
        description="Network operations require approval.",
        action_pattern=r"\b(download|upload|http|https|api)\b",
        max_risk_level=10,
        requires_approval=True,
      ),
    ]
    for rule in defaults:
      self.add_rule(rule)
