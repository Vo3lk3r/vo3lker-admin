from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class SecurityRule:
  rule_id: str
  action_pattern: str
  max_risk: int = 10
  allow: bool = True
  sandbox_root: str | None = None
  enabled: bool = True


@dataclass(slots=True)
class SecurityDecision:
  allowed: bool
  requires_sandbox: bool = False
  reasons: list[str] = field(default_factory=list)
  evaluated_at: str = field(default_factory=_utc_now_iso)


class SecurityLayer:
  def __init__(self, default_sandbox_root: str | None = None) -> None:
    self._lock = RLock()
    self._rules: dict[str, SecurityRule] = {}
    self._default_sandbox_root = default_sandbox_root

  def add_rule(self, rule: SecurityRule) -> None:
    with self._lock:
      self._rules[rule.rule_id] = rule

  def evaluate(self, action: str, risk_level: int, target_path: str | None = None) -> SecurityDecision:
    if risk_level < 0 or risk_level > 10:
      raise ValueError("Risk level must be between 0 and 10.")

    decision = SecurityDecision(allowed=True)
    with self._lock:
      for rule in self._rules.values():
        if not rule.enabled:
          continue
        if not re.search(rule.action_pattern, action):
          continue
        if risk_level > rule.max_risk:
          decision.allowed = False
          decision.reasons.append(f"{rule.rule_id}: risk {risk_level} exceeds max {rule.max_risk}.")
        if not rule.allow:
          decision.allowed = False
          decision.reasons.append(f"{rule.rule_id}: action denied by policy.")
        if rule.sandbox_root:
          decision.requires_sandbox = True
          if target_path and not _is_within(target_path, rule.sandbox_root):
            decision.allowed = False
            decision.reasons.append(f"{rule.rule_id}: target path outside sandbox root.")

    root = self._default_sandbox_root
    if root:
      decision.requires_sandbox = True
      if target_path and not _is_within(target_path, root):
        decision.allowed = False
        decision.reasons.append("Default sandbox violation.")
    if not decision.reasons:
      decision.reasons.append("Security check passed.")
    return decision

  def install_default_rules(self) -> None:
    self.add_rule(
      SecurityRule(
        rule_id="deny-destructive",
        action_pattern=r"\b(delete|wipe|format|destroy)\b",
        max_risk=3,
        allow=False,
      )
    )
    self.add_rule(
      SecurityRule(
        rule_id="sandbox-file-ops",
        action_pattern=r"\b(write|modify|execute|shell)\b",
        max_risk=10,
        allow=True,
        sandbox_root=self._default_sandbox_root,
      )
    )


def _is_within(target_path: str, root_path: str) -> bool:
  target = os.path.abspath(target_path)
  root = os.path.abspath(root_path)
  return os.path.commonpath([target, root]) == root
