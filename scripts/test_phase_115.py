import asyncio
import os
import sys

# Add src to path
sys.path.append(os.path.join(os.getcwd(), "src"))

from shared_state import SharedStateManager


async def test_phase_115_checkpoints():
    print("--- Testing Phase 115: Semantic State Rollback ---")

    manager = SharedStateManager(max_history=50)

    # 1. Initial State
    await manager.set("config_v1", {"status": "active", "version": 1.0})
    print("Initial state set.")

    # 2. Set Checkpoint 'stable_base'
    await manager.set_checkpoint("stable_base", "Baseline configuration for tests")
    print("Checkpoint 'stable_base' created.")

    # 3. Modify state
    await manager.set("config_v1", {"status": "experimental", "version": 1.1})
    await manager.set("temp_key", "temporary_value")
    print("State modified (experimental).")

    current_val = manager.get("config_v1")
    print(f"Current value: {current_val}")

    # 4. Rollback to 'stable_base'
    print("Rolling back to 'stable_base'...")
    success = await manager.rollback_to_checkpoint("stable_base")

    if success:
        restored_val = manager.get("config_v1")
        temp_val = manager.get("temp_key")
        print(f"Restored value: {restored_val}")
        print(f"Temporary key (should be None): {temp_val}")

        if restored_val and restored_val.get("status") == "active":
            print("SUCCESS: Rollback restored the exact state from checkpoint.")
        else:
            print("FAILURE: State not restored correctly.")
    else:
        print("FAILURE: Rollback to checkpoint failed.")


if __name__ == "__main__":
    asyncio.run(test_phase_115_checkpoints())
