from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class SafetyResult:
  safe: bool
  reasons: list[str] = field(default_factory=list)


class SafetyGuard:
  def enforce_security_rules(self, risk_score: float, autonomy_level: float, emergency_shutdown: bool) -> SafetyResult:
    reasons: list[str] = []
    if emergency_shutdown:
      reasons.append("emergency_shutdown_active")
    if risk_score > 0.9:
      reasons.append("risk_above_hard_limit")
    if autonomy_level > 0.95 and risk_score > 0.7:
      reasons.append("autonomy_risk_conflict")
    return SafetyResult(safe=len(reasons) == 0, reasons=reasons)
