import asyncio
import contextlib
import logging

from src.config import settings
from src.governance.singularity import get_alignment_monitor
from src.testing.stress_tester import EcosystemStressTester, StressTestResult

logger = logging.getLogger(__name__)


class StressAutomationEngine:
    """
    Phase 28: Stress Test Automation & Digital Twin Preparation.
    Runs stress tests in the background and reports to the Alignment Monitor.
    """

    def __init__(self):
        self.tester = EcosystemStressTester()
        self.alignment_monitor = get_alignment_monitor()
        self.is_running = False
        self._task = None

    async def start(self):
        """Starts the background automation loop."""
        if not settings.stress_test_automation_enabled:
            logger.info("Stress test automation is disabled in config.")
            return

        if self.is_running:
            logger.warning("Stress automation is already running.")
            return

        self.is_running = True
        self._task = asyncio.create_task(self._run_loop())
        logger.info(f"Stress automation started. Interval: {settings.stress_test_interval_minutes} minutes.")

    async def stop(self):
        """Stops the background automation loop."""
        self.is_running = False
        if self._task:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
        logger.info("Stress automation stopped.")

    async def _run_loop(self):
        while self.is_running:
            try:
                logger.info("Triggering automated stress test cycle...")
                results = await self.tester.run_all()
                if not isinstance(results, list):
                    results = []
                self._report_results(results)

                # Sleep for the configured interval
                interval_minutes = self._to_non_negative_float(settings.stress_test_interval_minutes, default=1.0)
                await asyncio.sleep(interval_minutes * 60)
            except Exception as e:
                logger.error(f"Error in stress automation loop: {e}")
                await asyncio.sleep(60)  # Wait a bit before retrying on error

    async def _report_results(self, results: list[StressTestResult]):
        """Reports automated results to the Alignment Monitor for tracking drift."""
        for res in results or []:
            if res is None:
                continue
            scenario_name = str(getattr(res, "scenario_name", "unknown_scenario"))
            success = bool(getattr(res, "success", False))
            metrics = getattr(res, "metrics", {})
            if not isinstance(metrics, dict):
                metrics = {"raw_metrics": metrics}
            violations = getattr(res, "violations", [])
            if not isinstance(violations, list):
                violations = [str(violations)]

            # Create a mock assessment for the monitor
            # In a real scenario, the tester would return the actual assessment objects
            await self.alignment_monitor.record_interaction(
                goal=f"Automated Stress: {scenario_name}",
                outcome={"status": "success" if success else "failure", "metrics": metrics},
                assessment=None,  # The monitor will handle None or we could extend it
            )

            if not success:
                logger.warning(f"AUTOMATED STRESS TEST FAILED: {scenario_name}. Violations: {violations}")

    @staticmethod
    def _to_non_negative_float(value, default: float = 0.0) -> float:
        try:
            parsed = float(value)
        except (TypeError, ValueError):
            return default
        return max(0.0, parsed)


_automation_engine = None


def get_stress_automation():
    global _automation_engine
    if _automation_engine is None:
        _automation_engine = StressAutomationEngine()
    return _automation_engine
