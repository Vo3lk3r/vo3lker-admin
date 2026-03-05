from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class MarketOpportunity:
  opportunity_id: str
  segment: str
  expected_value: float
  confidence: float
  created_at: str = field(default_factory=_utc_now_iso)
  metadata: dict[str, Any] = field(default_factory=dict)


class MarketScanner:
  def scan_market(self, signals: dict[str, Any]) -> list[MarketOpportunity]:
    demand = float(signals.get("demand", 0.5))
    growth = float(signals.get("growth", 0.5))
    automation_gap = float(signals.get("automation_gap", 0.4))
    return [
      MarketOpportunity(
        opportunity_id=f"opp-{uuid4()}",
        segment="core_ops",
        expected_value=round((demand * 0.6) + (growth * 0.4), 6),
        confidence=0.85,
      ),
      MarketOpportunity(
        opportunity_id=f"opp-{uuid4()}",
        segment="automation",
        expected_value=round((automation_gap * 0.7) + (growth * 0.3), 6),
        confidence=0.78,
      ),
    ]
