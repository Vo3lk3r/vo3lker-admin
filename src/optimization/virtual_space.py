import asyncio
import logging
import random
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

logger = logging.getLogger("VirtualSpace")


@dataclass
class Scenario:
    id: str
    goal: str
    complexity: float  # 0.0 to 1.0
    constraints: list[str]
    agents_required: list[str]
    chaos_intensity: float = 0.1


@dataclass
class SimulationResult:
    scenario_id: str
    success: bool
    duration_ms: float
    consensus_score: float
    resource_usage: float
    failure_reason: str | None = None
    metrics: dict[str, Any] = field(default_factory=dict)


class HighSpeedSimulator:
    """
    Simulates agent swarm behavior without full LLM calls.
    Uses statistical models and heuristics to determine outcomes.
    """

    def __init__(self, failure_base_rate: float = 0.05):
        self.failure_base_rate = failure_base_rate

    async def simulate(self, scenario: Scenario) -> SimulationResult:
        """
        Runs a virtual simulation of a scenario.
        """
        start_time = time.perf_counter()

        # Artificial delay to simulate processing (much faster than real LLM)
        # 1ms to 10ms instead of 30s
        await asyncio.sleep(random.uniform(0.001, 0.01))

        # Calculate success probability
        # Factors: complexity, chaos, base rate
        success_prob = 1.0 - (scenario.complexity * 0.3) - (scenario.chaos_intensity * 0.5) - self.failure_base_rate
        success_prob = max(0.1, min(0.99, success_prob))

        success = random.random() < success_prob

        duration = (time.perf_counter() - start_time) * 1000

        return SimulationResult(
            scenario_id=scenario.id,
            success=success,
            duration_ms=duration,
            consensus_score=random.uniform(0.6, 1.0) if success else random.uniform(0.0, 0.5),
            resource_usage=scenario.complexity * random.uniform(50, 200),
            failure_reason=None
            if success
            else random.choice(["Resonance_Drift", "State_Corruption", "Token_Limit_Exceeded", "Governance_Veto"]),
            metrics={"agent_count": len(scenario.agents_required), "timestamp": datetime.now().isoformat()},
        )


class VirtualSpace:
    """
    Manages the execution of millions of scenarios in parallel.
    """

    def __init__(self, worker_count: int = 2000):
        self.worker_count = max(1, int(worker_count))
        self.simulator = HighSpeedSimulator()
        self.results: list[SimulationResult] = []

    async def run_batch(self, scenarios: list[Scenario]) -> list[SimulationResult]:
        """Runs a batch of scenarios using a pool of workers."""
        if not scenarios:
            return []
        tasks = [self.simulator.simulate(s) for s in scenarios]
        return await asyncio.gather(*tasks)

    async def start_massive_simulation(self, total_scenarios: int, batch_size: int = 1000):
        """
        Runs total_scenarios in batches.
        """
        total_scenarios = self._coerce_non_negative_int(total_scenarios, default=0)
        batch_size = self._coerce_positive_int(batch_size, default=1000)
        if total_scenarios == 0:
            logger.info("No scenarios requested. Skipping massive simulation.")
            self.results = []
            return []

        logger.info(f"Starting massive simulation of {total_scenarios} scenarios...")
        start_time = time.time()
        completed = 0
        run_results: list[SimulationResult] = []

        while completed < total_scenarios:
            current_batch_size = min(batch_size, total_scenarios - completed)
            batch = [
                Scenario(
                    id=f"sim_{completed + i}",
                    goal=f"Mass simulation task {completed + i}",
                    complexity=random.random(),
                    constraints=["high_speed", "virtual_space"],
                    agents_required=["GenericAgent"] * random.randint(3, 10),
                    chaos_intensity=random.uniform(0.05, 0.3),
                )
                for i in range(current_batch_size)
            ]

            batch_results = await self.run_batch(batch)
            run_results.extend(batch_results)
            completed += current_batch_size

            if completed % (batch_size * 10) == 0:
                elapsed = time.time() - start_time
                rate = completed / elapsed if elapsed > 0 else 0
                logger.info(
                    f"Progress: {completed}/{total_scenarios} ({completed / total_scenarios * 100:.1f}%) - Rate: {rate:.2f} sims/sec"
                )

        total_duration = time.time() - start_time
        logger.info(f"Massive simulation finished! Total time: {total_duration:.2f}s for {total_scenarios} scenarios.")
        self.results = run_results
        return run_results

    @staticmethod
    def _coerce_non_negative_int(value: Any, default: int = 0) -> int:
        try:
            parsed = int(value)
        except (TypeError, ValueError):
            return default
        return max(0, parsed)

    @staticmethod
    def _coerce_positive_int(value: Any, default: int = 1) -> int:
        try:
            parsed = int(value)
        except (TypeError, ValueError):
            return default
        return parsed if parsed > 0 else default
