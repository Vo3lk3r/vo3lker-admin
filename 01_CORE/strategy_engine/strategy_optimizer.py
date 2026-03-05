from __future__ import annotations

from typing import Dict


class StrategyOptimizer:
    def optimize(self, plan: Dict[str, object], feedback: Dict[str, object]) -> Dict[str, object]:
        success_rate = float(feedback.get("success_rate", 0.0))
        confidence = "high" if success_rate >= 0.65 else "medium" if success_rate >= 0.35 else "low"
        optimized = dict(plan)
        optimized["execution_confidence"] = confidence
        optimized["adjustment"] = "scale" if confidence == "high" else "iterate" if confidence == "medium" else "rework"
        return optimized
