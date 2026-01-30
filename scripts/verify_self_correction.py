import asyncio

from src.agents.interlock import get_interlock_engine
from src.governance.recovery import get_recovery_engine
from src.governance.singularity import get_alignment_monitor
from src.shared_state import get_shared_state_manager


async def verify_self_correction():
    print("--- Verifying Phase 86: Self-Correction ---")
    recovery = get_recovery_engine()
    state_manager = get_shared_state_manager()
    monitor = get_alignment_monitor()
    interlock = get_interlock_engine()

    # 1. Force a halt with drift reason
    print("\n1. Triggering halt with drift reason...")
    await interlock.trigger_emergency_stop("Simulated critical drift for correction test")

    # 2. Run Diagnosis
    print("\n2. Running Diagnosis (Generating suggestions)...")
    diagnosis = await recovery.diagnose_halt()
    suggestions = diagnosis.get("suggested_corrections", [])
    print(f"Suggestions found: {len(suggestions)}")
    for s in suggestions:
        print(f" - [{s['type']}] {s['action']}: {s['reason']}")

    if not suggestions:
        print("FAIL: No suggestions generated for drift reason.")
        return

    # 3. Apply Correction
    print("\n3. Applying Corrections...")
    success = await recovery.apply_autonomous_corrections()
    print(f"Application success: {success}")

    # 4. Verify specific impact (state reset for alignment history)
    if any(s["target"] == "alignment_history" for s in suggestions):
        print(f"\n4. Verifying history reset. Current history length: {len(monitor.history)}")
        if len(monitor.history) <= 2:
            print("SUCCESS: Alignment history cleared as expected.")
        else:
            print(f"WARNING: History length {len(monitor.history)} is more than expected (<=2).")

    # 5. Verify config override
    override = state_manager.get("config:overrides:ethics_agent:temperature")
    if override == 0.1:
        print("SUCCESS: Config override for ethics temperature set to 0.1.")
    else:
        print(f"FAIL: Config override not found or incorrect: {override}")

    # 6. Cleanup
    print("\n6. Cleaning up...")
    await state_manager.set("global:interlock:status", "STABLE")
    await state_manager.set("global:interlock:reason", None)
    print("System restored to STABLE.")


if __name__ == "__main__":
    asyncio.run(verify_self_correction())
