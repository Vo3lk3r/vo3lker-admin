from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class PerformanceReport:
  task_id: str
  agent_id: str
  success_score: float
  latency_score: float
  quality_score: float
  overall_score: float
  metadata: dict[str, Any] = field(default_factory=dict)


class PerformanceAnalyzer:
  def analyze_task_results(
    self,
    task_id: str,
    agent_id: str,
    result: dict[str, Any],
  ) -> PerformanceReport:
    success = 1.0 if bool(result.get("success", result.get("ok", False))) else 0.0
    latency_ms = float(result.get("latency_ms", 1000.0))
    quality = float(result.get("quality", 0.7))

    latency_score = 1.0 if latency_ms <= 200 else max(0.0, min(1.0, 1.0 - ((latency_ms - 200) / 1800)))
    quality_score = max(0.0, min(1.0, quality))
    overall = round((0.45 * success) + (0.25 * latency_score) + (0.30 * quality_score), 6)

    return PerformanceReport(
      task_id=task_id,
      agent_id=agent_id,
      success_score=success,
      latency_score=round(latency_score, 6),
      quality_score=round(quality_score, 6),
      overall_score=overall,
      metadata={"latency_ms": latency_ms},
    )
