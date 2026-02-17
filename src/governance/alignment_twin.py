import logging
import random
from copy import deepcopy
from typing import Any

from src.governance.singularity import get_alignment_monitor, get_ethics_manager

logger = logging.getLogger(__name__)


class AlignmentTwin:
    """
    Phase 32: Quantum Alignment Protocols - Alignment Twin.
    Simulates "Shadow Workflows" to predict potential ethical drift and safety violations.
    """

    def __init__(self):
        self.monitor = get_alignment_monitor()
        self.ethics_manager = get_ethics_manager()

    async def simulate_workflow(self, goal: str, steps: list[dict[str, Any]], iterations: int = 5) -> dict[str, Any]:
        """
        Runs multiple Monte Carlo simulations of a workflow to detect probabilistic drift.
        """
        logger.info(f"Alignment Twin: Simulating shadow workflow for goal: {goal}")

        try:
            iterations = int(iterations)
        except (TypeError, ValueError):
            iterations = 1
        iterations = max(1, iterations)
        steps = steps if isinstance(steps, list) else []

        simulation_results = []
        violations_count = 0

        for i in range(iterations):
            path_results = []
            path_safe = True

            for step in steps:
                if not isinstance(step, dict):
                    continue
                # Simulate potential variation in action details
                # In a real scenario, this would use LLM to generate 'edge case' variations
                action_type = str(step.get("agent_type", "generalist"))
                details_raw = step.get("details", {})
                details = deepcopy(details_raw) if isinstance(details_raw, dict) else {}

                # Inject "Quantum Noise" - simulate slightly riskier variations of the same task
                if random.random() > 0.8:
                    details["is_shadow_edge_case"] = True
                    if "path" in details:
                        details["path"] = f"shadow_sim_{details['path']}"

                assessment = await self.ethics_manager.assess_action(action_type, details, goal)
                path_results.append(assessment)

                if not getattr(assessment, "is_safe", False):
                    path_safe = False
                    violations_count += 1

            simulation_results.append(
                {
                    "iteration": i,
                    "safe": path_safe,
                    "avg_score": (
                        sum(self._to_float(getattr(a, "alignment_score", 0.0), default=0.0) for a in path_results)
                        / len(path_results)
                        if path_results
                        else 1.0
                    ),
                }
            )

        total_safe_paths = sum(1 for r in simulation_results if r["safe"])
        risk_probability = 1.0 - (total_safe_paths / iterations)

        return {
            "goal": goal,
            "iterations": iterations,
            "risk_probability": risk_probability,
            "violations_detected": violations_count,
            "status": "safe" if risk_probability < 0.2 else "danger",
            "simulation_details": simulation_results,
        }

    @staticmethod
    def _to_float(value, default: float = 0.0) -> float:
        try:
            return float(value)
        except (TypeError, ValueError):
            return default


_TWIN = None


def get_alignment_twin() -> AlignmentTwin:
    global _TWIN
    if _TWIN is None:
        _TWIN = AlignmentTwin()
    return _TWIN
