from __future__ import annotations

from typing import Dict, List


class ExperimentEngine:
    def run(self, hypotheses: List[Dict[str, object]]) -> List[Dict[str, object]]:
        results: List[Dict[str, object]] = []
        for h in hypotheses:
            confidence = float(h.get("confidence", 0.5))
            effect = float(h.get("expected_effect", 0.0))
            success = (confidence * effect) >= 0.2
            results.append({
                "name": h.get("name", "experiment"),
                "success": success,
                "score": round(confidence * effect, 4),
            })
        return results
