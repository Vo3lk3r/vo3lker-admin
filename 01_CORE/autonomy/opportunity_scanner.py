from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class Opportunity:
  source: str
  summary: str
  impact: float
  confidence: float
  metadata: dict[str, Any] = field(default_factory=dict)
  detected_at: str = field(default_factory=_utc_now_iso)


class OpportunityScanner:
  def scan_opportunities(self, signals: dict[str, Any]) -> list[Opportunity]:
    ops: list[Opportunity] = []
    backlog = int(signals.get("backlog", 0))
    error_rate = float(signals.get("error_rate", 0.0))
    utilization = float(signals.get("utilization", 0.0))

    if backlog > 10:
      ops.append(Opportunity(source="queue", summary="Backlog reduction opportunity", impact=0.8, confidence=0.9, metadata={"backlog": backlog}))
    if error_rate > 0.1:
      ops.append(Opportunity(source="runtime", summary="Error remediation opportunity", impact=0.9, confidence=0.85, metadata={"error_rate": error_rate}))
    if utilization < 0.5:
      ops.append(Opportunity(source="resources", summary="Unused capacity opportunity", impact=0.6, confidence=0.7, metadata={"utilization": utilization}))
    if not ops:
      ops.append(Opportunity(source="baseline", summary="Maintain stability opportunity", impact=0.3, confidence=0.95))
    return ops
