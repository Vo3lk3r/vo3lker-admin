from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, Optional, Union

from approval_gate import ApprovalGate
from audit_engine import AuditEngine
from compliance_engine import ComplianceEngine
from ethics_engine import EthicsEngine
from governance_dashboard import GovernanceDashboard
from incident_response import IncidentResponse
from permission_manager import PermissionManager
from policy_engine import PolicyEngine
from risk_assessment import RiskAssessment
from trust_score_engine import TrustScoreEngine


class GovernanceEngine:
    def __init__(self, log_file: Optional[Union[str, Path]] = None) -> None:
        self.policy = PolicyEngine()
        self.risk = RiskAssessment()
        self.permissions = PermissionManager()
        self.compliance = ComplianceEngine()
        self.audit = AuditEngine()
        self.approval = ApprovalGate(auto_approve_below=40)
        self.incidents = IncidentResponse()
        self.trust = TrustScoreEngine()
        self.ethics = EthicsEngine()
        self.dashboard = GovernanceDashboard()
        self.logger = self._build_logger(log_file)
        self.metrics = {
            "actions_evaluated": 0,
            "allowed": 0,
            "blocked": 0,
            "compliance_failures": 0,
            "permission_denied": 0,
            "policy_denied": 0,
            "ethics_denied": 0,
            "approval_denied": 0,
        }

    def define_policy(self, name: str, rule, description: str = "") -> None:
        self.policy.define_policy(name, rule, description)
        self.logger.info("Policy defined: %s", name)

    def set_permissions(self, actor: str, capabilities) -> None:
        self.permissions.grant(actor, capabilities)

    def set_trust_score(self, actor: str, score: int) -> None:
        self.trust.set_score(actor, score)

    def evaluate_action(self, action: Dict[str, Any], override_approval: bool = False) -> Dict[str, Any]:
        self.metrics["actions_evaluated"] += 1
        actor = str(action.get("actor", "unknown"))
        capability = str(action.get("capability", ""))

        compliance = self.compliance.check(action)
        if not compliance["compliant"]:
            self.metrics["blocked"] += 1
            self.metrics["compliance_failures"] += 1
            result = self._block(action, "compliance_failure", f"Missing fields: {', '.join(compliance['missing_fields'])}")
            self.trust.adjust(actor, -5)
            return result

        if not self.permissions.is_allowed(actor, capability):
            self.metrics["blocked"] += 1
            self.metrics["permission_denied"] += 1
            result = self._block(action, "permission_denied", f"Actor '{actor}' lacks capability '{capability}'.")
            self.trust.adjust(actor, -3)
            return result

        ethics = self.ethics.evaluate(action)
        if not ethics["ethical"]:
            self.metrics["blocked"] += 1
            self.metrics["ethics_denied"] += 1
            result = self._block(action, "ethics_denied", str(ethics["reason"]))
            self.trust.adjust(actor, -20)
            return result

        policy_eval = self.policy.evaluate(action)
        if not bool(policy_eval["allowed"]):
            self.metrics["blocked"] += 1
            self.metrics["policy_denied"] += 1
            result = self._block(action, "policy_denied", str(policy_eval["reason"]))
            self.trust.adjust(actor, -8)
            return result

        risk_eval = self.risk.assess(action)
        trust_score = self.trust.get_score(actor)
        if trust_score < 30 and int(risk_eval["risk_score"]) >= 35:
            self.metrics["blocked"] += 1
            result = self._block(action, "trust_gate", f"Low trust score ({trust_score}) for medium/high risk action.")
            self.trust.adjust(actor, -5)
            return result

        approval_eval = self.approval.evaluate(int(risk_eval["risk_score"]), override_approved=override_approval)
        if not bool(approval_eval["approved"]):
            self.metrics["blocked"] += 1
            self.metrics["approval_denied"] += 1
            result = self._block(action, "approval_required", "Action requires explicit approval.")
            return result

        self.metrics["allowed"] += 1
        self.audit.record("action_allowed", {"action": action, "risk": risk_eval, "trust": trust_score})
        self.trust.adjust(actor, 1)
        self.logger.info("Allowed action for actor '%s' capability '%s'.", actor, capability)
        return {
            "allowed": True,
            "risk": risk_eval,
            "trust_score": self.trust.get_score(actor),
            "approval": approval_eval,
        }

    def _block(self, action: Dict[str, Any], reason_code: str, reason: str) -> Dict[str, Any]:
        severity = "high" if reason_code in {"ethics_denied", "trust_gate", "policy_denied"} else "medium"
        incident = self.incidents.open_incident(action, reason=reason, severity=severity)
        self.audit.record("action_blocked", {"action": action, "reason_code": reason_code, "reason": reason, "incident": incident})
        self.logger.warning("Blocked action (%s): %s", reason_code, reason)
        return {
            "allowed": False,
            "reason_code": reason_code,
            "reason": reason,
            "incident": incident,
        }

    def get_dashboard(self) -> Dict[str, Any]:
        trust_map = dict(self.trust._scores)
        return self.dashboard.render(self.metrics, trust_map, self.incidents.list_incidents())

    def list_audit_records(self):
        return self.audit.list_records()

    @staticmethod
    def _build_logger(log_file: Optional[Union[str, Path]]) -> logging.Logger:
        target = Path(log_file) if log_file else Path(__file__).with_name("governance.log")
        target.parent.mkdir(parents=True, exist_ok=True)
        logger = logging.getLogger("vo3lkr.governance")
        logger.setLevel(logging.INFO)
        if not any(
            isinstance(handler, logging.FileHandler) and Path(handler.baseFilename) == target
            for handler in logger.handlers
        ):
            handler = logging.FileHandler(target, encoding="utf-8")
            formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        logger.propagate = False
        return logger
