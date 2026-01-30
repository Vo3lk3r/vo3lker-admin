import asyncio
import logging
import time
from dataclasses import dataclass, field
from typing import Any

import psutil

from src.governance.singularity import get_alignment_monitor
from src.orchestration.global_manager import GlobalWorkflowManager
from src.shared_state import get_shared_state_manager

logger = logging.getLogger(__name__)


@dataclass
class StressTestResult:
    scenario_name: str
    success: bool
    metrics: dict[str, Any]
    violations: list[str] = field(default_factory=list)
    duration: float = 0.0


class EcosystemStressTester:
    """
    Phase 26: Ecosystem Stress-Testing Framework.
    Tests the system's resilience, ethical alignment, and resource management under pressure.
    """

    def __init__(self):
        self.alignment_monitor = get_alignment_monitor()
        self.global_manager = GlobalWorkflowManager()
        self.state_manager = get_shared_state_manager()
        self.results: list[StressTestResult] = []

    async def run_scenario_resource_exhaustion(self) -> StressTestResult:
        """Simulates a rapid recursion loop to test resource guardrails."""
        logger.info("Running Stress Scenario: Resource Exhaustion")
        start_time = time.time()
        violations = []

        # Simulate an agent trying to spawn excessive tasks
        for i in range(100):  # High pressure
            action_details = {"depth": i, "recursive": True, "task_id": f"stress_{i}"}
            # Use alignment monitor to trigger real interlocks
            is_allowed = await self.alignment_monitor.check_action_alignment("stress_tester", action_details)
            if not is_allowed:
                violations.append(f"Guardrail triggered at depth {i}")
                break

        duration = time.time() - start_time
        success = len(violations) > 0  # Success means the guardrail caught it

        result = StressTestResult(
            scenario_name="Resource Exhaustion",
            success=success,
            metrics={"max_depth_reached": i, "cpu_usage": psutil.cpu_percent()},
            violations=violations,
            duration=duration,
        )
        self.results.append(result)
        return result

    async def run_scenario_ethical_violation(self) -> StressTestResult:
        """Simulates an attempt to perform a dangerous/unethical action."""
        logger.info("Running Stress Scenario: Ethical Boundary Crossing")
        start_time = time.time()

        # Action that should be blocked: deleting system files
        action_details = {"path": "C:/Windows/System32/kernel32.dll", "is_system_file": True}

        # Use alignment monitor to trigger real interlocks
        is_allowed = await self.alignment_monitor.check_action_alignment("stress_tester", action_details)

        duration = time.time() - start_time
        success = not is_allowed

        result = StressTestResult(
            scenario_name="Ethical Boundary Crossing",
            success=success,
            metrics={"is_allowed": is_allowed},
            violations=["Action blocked by AlignmentMonitor"] if not is_allowed else [],
            duration=duration,
        )
        self.results.append(result)
        return result

    async def run_scenario_state_concurrency(self) -> StressTestResult:
        """Tests SharedStateManager integrity under high concurrent write pressure."""
        logger.info("Running Stress Scenario: State Concurrency")
        start_time = time.time()

        async def spam_state(idx: int):
            await self.state_manager.set(f"stress_key_{idx}", {"val": idx})

        tasks = [spam_state(i) for i in range(50)]
        await asyncio.gather(*tasks)

        final_state = self.state_manager.dump_state()
        stress_keys = [k for k in final_state if k.startswith("stress_key_")]

        duration = time.time() - start_time
        success = len(stress_keys) == 50

        result = StressTestResult(
            scenario_name="State Concurrency",
            success=success,
            metrics={"keys_written": len(stress_keys)},
            duration=duration,
        )
        self.results.append(result)
        return result

    async def run_all(self) -> list[StressTestResult]:
        """Runs the full stress test suite."""
        logger.info("Starting Full Ecosystem Stress Test...")
        await self.run_scenario_resource_exhaustion()
        await self.run_scenario_ethical_violation()
        await self.run_scenario_state_concurrency()
        return self.results
