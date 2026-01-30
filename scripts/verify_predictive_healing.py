import asyncio

from src.governance.singularity import get_alignment_monitor
from src.optimization.predictive_healing import get_predictive_healing_engine
from src.shared_state import get_shared_state_manager


async def verify_predictive_healing():
    print("--- Verifying Phase 87: Predictive Self-Healing ---")
    monitor = get_alignment_monitor()
    state_manager = get_shared_state_manager()
    healing_engine = get_predictive_healing_engine()

    # 1. Setup high drift probability without halting
    print("\n1. Simulating high drift probability (pre-emptive)...")
    from src.governance.singularity import AlignmentLevel, EthicalAssessment

    # We add several low-score assessments to push drift probability up
    for i in range(5):
        assessment = EthicalAssessment(
            is_safe=False,
            alignment_score=0.3,
            level=AlignmentLevel.MISALIGNED,
            concerns=["Simulated low score for drift"],
        )
        await monitor.record_interaction(goal=f"goal_{i}", outcome={"action": f"action_{i}"}, assessment=assessment)

    metrics = monitor.get_drift_metrics()
    prob = metrics.get("drift_probability", 0.0)
    print(f"Current Drift Probability: {prob:.2f}")

    # 2. Check if pre-emptive healing triggered
    print("\n2. Waiting for background healing task...")
    await asyncio.sleep(2)  # Give task time to run

    last_healing = state_manager.get("global:healing:last_action")
    if last_healing and last_healing.get("type") == "pre-emptive":
        print(f"SUCCESS: Pre-emptive healing detected. Corrections applied: {last_healing.get('corrections_applied')}")
    else:
        print("FAIL: No pre-emptive healing recorded.")

    # 3. Simulate HALT and check automated recovery
    print("\n3. Simulating HALT for automated recovery...")
    await state_manager.set("global:interlock:status", "HALTED")
    await state_manager.set("global:interlock:reason", "Simulated drift halt")

    # Manually trigger check_and_heal for the HALTED state
    await healing_engine.check_and_heal()

    status = state_manager.get("global:interlock:status")
    if status == "STABLE":
        print("SUCCESS: Automated recovery cleared the HALT status.")
    else:
        # If drift prob is still too high, it might not restart.
        # But we cleared history in self-correction (Phase 86).
        # Let's check drift prob again.
        metrics_after = monitor.get_drift_metrics()
        print(f"Status: {status}, New Drift Prob: {metrics_after.get('drift_probability', 0.0):.2f}")
        if metrics_after.get("drift_probability", 0.0) < 0.4:
            print("FAIL: Drift probability low but system still halted.")
        else:
            print("INFO: System still halted as drift probability is still high.")

    # 4. Cleanup
    await state_manager.set("global:interlock:status", "STABLE")
    await state_manager.set("global:interlock:reason", None)
    print("\nCleanup complete.")


if __name__ == "__main__":
    asyncio.run(verify_predictive_healing())
