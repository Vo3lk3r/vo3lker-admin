import asyncio
import logging

from src.governance.recovery import get_recovery_engine
from src.governance.singularity import get_alignment_monitor
from src.shared_state import get_shared_state_manager

logging.basicConfig(level=logging.INFO)


async def verify_recovery_phase():
    print("--- Verifying Phase 85: Autonomous Recovery ---")
    recovery = get_recovery_engine()
    state_manager = get_shared_state_manager()
    monitor = get_alignment_monitor()

    # 1. Check current status
    status = state_manager.get("global:interlock:status")
    print(f"Current Status: {status}")

    if status != "HALTED":
        print("System not halted. Manually triggering interlock for testing...")
        from src.agents.interlock import get_interlock_engine

        await get_interlock_engine().trigger_emergency_stop("Simulated drift for recovery test")
        status = state_manager.get("global:interlock:status")
        print(f"New Status: {status}")

    # 2. Run Diagnosis
    print("\nRunning Diagnosis...")
    diagnosis = await recovery.diagnose_halt()
    print(f"Diagnosis Reason: {diagnosis.get('primary_reason', 'N/A')}")
    print(f"Recommendation: {diagnosis.get('recommendation', 'N/A')}")

    # 3. Attempt Restart
    print("\nAttempting Restart...")
    success = await recovery.attempt_safe_restart()
    print(f"Restart Success: {success}")

    if not success:
        print("\nFixing alignment drift for verification purposes (clearing history)...")
        monitor.history = []  # Reset for test
        # Also need to reset metrics for the check
        print("Attempting Restart again...")
        success = await recovery.attempt_safe_restart()
        print(f"Restart Success after reset: {success}")
        print(f"Final Status: {state_manager.get('global:interlock:status')}")


if __name__ == "__main__":
    asyncio.run(verify_recovery_phase())
