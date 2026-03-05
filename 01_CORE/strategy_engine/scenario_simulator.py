from __future__ import annotations

from typing import Dict, List


class ScenarioSimulator:
    def simulate(self, projects: List[Dict[str, object]], scenario: str = "base") -> List[Dict[str, object]]:
        multiplier = {
            "optimistic": 1.25,
            "base": 1.0,
            "stress": 0.75,
        }.get(scenario, 1.0)

        outputs: List[Dict[str, object]] = []
        for item in projects:
            impact = float(item.get("impact", 0.0))
            cost = float(item.get("cost", 0.0))
            risk = float(item.get("risk", 0.5))
            score = (impact * multiplier) - cost - (risk * 0.5)
            outputs.append({
                "name": item.get("name", "unknown"),
                "scenario": scenario,
                "projected_score": round(score, 4),
            })
        outputs.sort(key=lambda x: float(x["projected_score"]), reverse=True)
        return outputs
