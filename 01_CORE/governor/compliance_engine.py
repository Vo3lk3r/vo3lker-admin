from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class ComplianceResult:
  compliant: bool
  violations: list[str] = field(default_factory=list)
  metadata: dict[str, Any] = field(default_factory=dict)


class ComplianceEngine:
  def check_compliance(self, action: dict[str, Any]) -> ComplianceResult:
    violations: list[str] = []
    if bool(action.get("contains_secret", False)):
      violations.append("secret_exposure")
    if bool(action.get("outside_workspace", False)):
      violations.append("workspace_violation")
    if bool(action.get("unapproved_network", False)):
      violations.append("network_violation")
    return ComplianceResult(compliant=len(violations) == 0, violations=violations, metadata={"action_id": action.get("action_id", "")})
