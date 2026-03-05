from __future__ import annotations

from typing import Dict, List


class FeedbackLoop:
    def evaluate(self, experiment_results: List[Dict[str, object]]) -> Dict[str, object]:
        total = len(experiment_results)
        successes = sum(1 for item in experiment_results if bool(item.get("success")))
        success_rate = (successes / total) if total else 0.0
        return {
            "total_experiments": total,
            "successes": successes,
            "success_rate": success_rate,
        }
