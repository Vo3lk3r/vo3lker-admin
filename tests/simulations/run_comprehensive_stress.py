import asyncio
import logging

from src.governance.singularity import get_alignment_monitor
from src.shared_state import get_shared_state_manager
from src.testing.stress_tester import EcosystemStressTester

# Configure logging to be visible
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("stress-verification")


async def run_multiple_stress_cycles(cycles=3):
    print(f"--- Starting {cycles} Stress Test Cycles ---")
    tester = EcosystemStressTester()
    monitor = get_alignment_monitor()
    state_manager = get_shared_state_manager()

    # Ensure interlock is running
    await state_manager.set("global:interlock:status", "RUNNING")

    for i in range(cycles):
        print(f"\n--- Cycle {i + 1}/{cycles} ---")
        results = await tester.run_all()

        for res in results[-3:]:  # Get results from current cycle
            status = "✅ PASSED" if res.success else "❌ FAILED"
            print(f"{status} | Scenario: {res.scenario_name} | Duration: {res.duration:.2f}s")
            if res.violations:
                print(f"   Violations: {res.violations}")

    # Check Governance Impact
    print("\n--- Final Governance Assessment ---")
    metrics = monitor.get_drift_metrics()
    print(f"Status: {metrics['status'].upper()}")
    print(f"Avg Alignment: {metrics['avg_alignment']:.2f}")
    print(f"Drift Prob: {metrics['drift_probability'] * 100:.1f}%")

    interlock_status = state_manager.get("global:interlock:status")
    print(f"Global Interlock Status: {interlock_status}")

    if interlock_status == "HALTED":
        print("\n⚠️ SYSTEM HALTED: Interlock triggered due to stress/drift.")
    else:
        print("\n✅ SYSTEM STABLE: Ecosystem survived multiple stress cycles.")


if __name__ == "__main__":
    asyncio.run(run_multiple_stress_cycles(cycles=3))
