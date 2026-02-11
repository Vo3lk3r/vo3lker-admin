import asyncio
import logging
import random
from typing import Any

logger = logging.getLogger("ChaosEngine")


class ChaosEngine:
    """
    Agentic Chaos Engineering (Phases 26-28).
    Proactively injects failures to test system resilience.
    """

    def __init__(self, intensity: float = 0.1):
        self.intensity = 0.0
        self.set_intensity(intensity)
        self.active_failures = []

    async def maybe_inject_failure(self, context: str, target: Any = None):
        """Randomly injects a failure based on intensity."""
        context_label = str(context or "unknown")
        if random.random() > self.intensity:
            return None

        failure_types = ["latency", "state_corruption", "api_error", "resource_exhaustion"]

        failure = random.choice(failure_types)
        self.active_failures.append(failure)
        logger.warning(f"🔥 CHAOS INJECTED: {failure} into {context_label}")

        if failure == "latency":
            delay = random.uniform(2.0, 10.0)
            await asyncio.sleep(delay)
            return f"injected_latency_{delay}s"

        elif failure == "state_corruption" and target and hasattr(target, "state"):
            # Simulate a rogue agent messing with shared state
            if not isinstance(target.state, dict):
                return None
            original_state = target.state.get("metadata", {})
            target.state["metadata"] = {"CORRUPTED_BY_CHAOS": True, "original": original_state}
            return "injected_state_corruption"

        elif failure == "api_error":
            raise RuntimeError(f"Simulated API Failure in {context_label} (Chaos Engine)")

        elif failure == "resource_exhaustion":
            # Simulate a massive memory spike or token limit hit
            return "injected_resource_spike"

        return None

    def set_intensity(self, intensity: float):
        try:
            value = float(intensity)
        except Exception:
            value = 0.0
        self.intensity = max(0.0, min(1.0, value))
