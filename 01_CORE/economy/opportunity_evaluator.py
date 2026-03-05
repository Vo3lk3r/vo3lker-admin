from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class OpportunityScore:
  opportunity_id: str
  expected_value: float
  confidence: float
  score: float
  metadata: dict[str, Any] = field(default_factory=dict)


class OpportunityEvaluator:
  def analyze_market_opportunities(self, opportunities: list[dict[str, Any]]) -> list[OpportunityScore]:
    rows: list[OpportunityScore] = []
    for row in opportunities:
      op_id = str(row.get("opportunity_id", ""))
      ev = float(row.get("expected_value", 0.0))
      conf = max(0.0, min(1.0, float(row.get("confidence", 0.5))))
      score = ev * conf
      rows.append(
        OpportunityScore(
          opportunity_id=op_id,
          expected_value=round(ev, 6),
          confidence=round(conf, 6),
          score=round(score, 6),
          metadata={k: v for k, v in row.items() if k not in {"opportunity_id", "expected_value", "confidence"}},
        )
      )
    rows.sort(key=lambda x: x.score, reverse=True)
    return rows
