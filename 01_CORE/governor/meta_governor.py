from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any

from agent_supervisor import AgentSupervisor
from audit_engine import AuditEngine
from autonomy_controller import AutonomyController
from compliance_engine import ComplianceEngine
from decision_validator import DecisionValidator
from policy_engine import Policy, PolicyEngine
from priority_manager import PriorityManager, PriorityRule
from resource_governor import ResourceGovernor
from safety_guard import SafetyGuard


class MetaGovernor:
  def __init__(self, root: str | Path) -> None:
    self.root = Path(root).resolve()
    self.audit = AuditEngine(self.root / "01_CORE" / "governor" / "governor.log")
    self.policy = PolicyEngine()
    self.autonomy = AutonomyController()
    self.priority = PriorityManager()
    self.safety = SafetyGuard()
    self.resources = ResourceGovernor()
    self.supervisor = AgentSupervisor()
    self.validator = DecisionValidator()
    self.compliance = ComplianceEngine()
    self._install_defaults()

  def define_system_policies(self, policies: list[Policy]) -> list[dict[str, Any]]:
    rows = self.policy.define_system_policies(policies)
    self.audit.audit_all_system_actions("define_system_policies", {"count": len(rows)})
    return [asdict(x) for x in rows]

  def control_autonomy_levels(self, level: float) -> dict[str, Any]:
    state = self.autonomy.control_autonomy_levels(level)
    self.audit.audit_all_system_actions("control_autonomy_levels", {"level": state.level})
    return asdict(state)

  def validate_system_decisions(self, decision: dict[str, Any]) -> dict[str, Any]:
    row = self.validator.validate_system_decisions(decision)
    self.audit.audit_all_system_actions("validate_system_decisions", {"valid": row.valid, "score": row.score})
    return asdict(row)

  def supervise_agents(self, agents: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = self.supervisor.supervise_agents(agents)
    self.audit.audit_all_system_actions("supervise_agents", {"count": len(rows)})
    return [asdict(x) for x in rows]

  def monitor_system_resources(self, usage: dict[str, float]) -> dict[str, Any]:
    row = self.resources.monitor_system_resources(usage)
    self.audit.audit_all_system_actions("monitor_system_resources", {"ok": row.ok, "pressure": row.pressure})
    return asdict(row)

  def enforce_security_rules(self, action_tag: str, risk_score: float) -> dict[str, Any]:
    allowed, reason = self.policy.enforce_security_rules(action_tag, risk_score)
    safety = self.safety.enforce_security_rules(risk_score, self.autonomy.state().level, self.autonomy.state().emergency_shutdown)
    final_allowed = allowed and safety.safe
    payload = {
      "allowed": final_allowed,
      "policy_reason": reason,
      "safety_reasons": safety.reasons,
    }
    self.audit.audit_all_system_actions("enforce_security_rules", payload)
    return payload

  def check_compliance(self, action: dict[str, Any]) -> dict[str, Any]:
    row = self.compliance.check_compliance(action)
    self.audit.audit_all_system_actions("check_compliance", {"compliant": row.compliant, "violations": row.violations})
    return asdict(row)

  def enable_emergency_shutdown(self, enabled: bool = True) -> dict[str, Any]:
    state = self.autonomy.enable_emergency_shutdown(enabled)
    self.audit.audit_all_system_actions("enable_emergency_shutdown", {"enabled": state.emergency_shutdown})
    return asdict(state)

  def _install_defaults(self) -> None:
    self.policy.define_system_policies(
      [
        Policy(policy_id="risk-default", description="Block very high risk operations", max_risk=0.85, tags={"general", "execution"}),
        Policy(policy_id="network-strict", description="Strict network policy", max_risk=0.6, tags={"network"}),
      ]
    )
    self.priority.set_priorities(
      [
        PriorityRule(domain="security", weight=1.5),
        PriorityRule(domain="stability", weight=1.3),
        PriorityRule(domain="feature", weight=1.0),
      ]
    )


def main() -> int:
  root = Path(__file__).resolve().parents[2]
  gov = MetaGovernor(root)
  gov.control_autonomy_levels(0.72)
  decision = gov.validate_system_decisions({"confidence": 0.82, "risk": 0.21})
  sec = gov.enforce_security_rules("execution", 0.5)
  comp = gov.check_compliance({"action_id": "a1", "contains_secret": False, "outside_workspace": False})
  agents = gov.supervise_agents([{"agent_id": "agent-a", "workload": 0.45}, {"agent_id": "agent-b", "workload": 0.95}])
  print({"decision_valid": decision["valid"], "security_allowed": sec["allowed"], "compliant": comp["compliant"], "agents": len(agents)})
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
