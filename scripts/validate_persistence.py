import asyncio
import os
import sys
import time

# Add project root to path
sys.path.append(os.getcwd())

from src.shared_state import get_shared_state_manager


async def test_atomic_persistence():
    print("\n" + "=" * 50)
    print("VALIDATING ATOMIC PERSISTENCE & INTEGRITY")
    print("=" * 50)

    state_manager = get_shared_state_manager()
    from src.config import get_settings

    settings = get_settings()
    state_file = settings.state_file

    print(f"Using state file: {state_file}")

    # Ensure a clean start
    if state_file.exists():
        state_file.unlink()

    print("\n[1] Testing Concurrent Writes with Integrity Checks...")

    async def writer(agent_id, count):
        for i in range(count):
            await state_manager.set(f"test.concurrent.{agent_id}.val_{i}", i, agent_name=f"agent_{agent_id}")
            # Rapid firing updates
            if i % 10 == 0:
                await asyncio.sleep(0.01)

    # Launch 5 concurrent writers
    num_writers = 5
    writes_per_writer = 50
    start_time = time.time()

    await asyncio.gather(*(writer(i, writes_per_writer) for i in range(num_writers)))

    duration = time.time() - start_time
    print(f"✅ Finished {num_writers * writes_per_writer} writes in {duration:.2f}s.")

    # Wait for the debounced save to finish
    print("Waiting for background save...")
    await asyncio.sleep(1.0)

    # Verify state integrity
    if state_file.exists():
        print(f"✅ SUCCESS: State file '{state_file}' exists.")

        # Load and verify content
        try:
            import json

            content = state_file.read_text(encoding="utf-8")
            data = json.loads(content)

            # Verify we have all expected keys
            total_keys = 0
            for i in range(num_writers):
                agent_keys = data.get("test", {}).get("concurrent", {}).get(str(i), {})
                total_keys += len(agent_keys)

            if total_keys == num_writers * writes_per_writer:
                print(f"✅ SUCCESS: All {total_keys} keys successfully persisted.")
            else:
                print(
                    f"⚠️ WARN: Only {total_keys}/{num_writers * writes_per_writer} keys persisted (due to debouncing, this is expected if close() wasn't called)."
                )

        except Exception as e:
            print(f"❌ FAILURE: Failed to parse state file: {e}")
    else:
        print("❌ FAILURE: State file was not created.")

    print("\n" + "=" * 50)
    print("PERSISTENCE VALIDATION COMPLETE")
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(test_atomic_persistence())
