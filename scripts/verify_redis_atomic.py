import asyncio
import json
import os
import sys
from pathlib import Path

# Add current directory to path
sys.path.append(os.getcwd())

from src.config import get_settings
from src.shared_state import InMemoryBackend, get_shared_state_manager


async def test_atomic_persistence():
    print("--- Phase 115: Atomic Persistence Check ---")
    settings = get_settings()
    state_file = Path("test_atomic_state.json")
    if state_file.exists():
        state_file.unlink()

    backend = InMemoryBackend(initial_state={"test": "initial"}, state_file=state_file)

    # Trigger a save
    await backend.set("key", "value")
    await backend.save()

    if state_file.exists():
        print(f"✅ SUCCESS: State file {state_file} created.")
        content = state_file.read_text()
        data = json.loads(content)
        if data.get("key") == "value":
            print("✅ SUCCESS: Data correctly persisted.")
        else:
            print("❌ FAILURE: Data mismatch.")
    else:
        print("❌ FAILURE: State file not created.")

    # Verify no tmp or lock files left
    tmp_file = state_file.with_suffix(".tmp")
    lock_file = state_file.with_suffix(".lock")

    if not tmp_file.exists() and not lock_file.exists():
        print("✅ SUCCESS: No stale tmp or lock files left.")
    else:
        print(f"❌ FAILURE: Stale files found. Tmp: {tmp_file.exists()}, Lock: {lock_file.exists()}")

    # Cleanup
    if state_file.exists():
        state_file.unlink()
    await backend.close()


async def test_redis_connection():
    print("\n--- Redis Backend Migration Check ---")
    os.environ["USE_REDIS"] = "true"
    manager = get_shared_state_manager()

    print(f"Backend type: {manager.backend.__class__.__name__}")

    # The RedisBackend should attempt connection and potentially fallback to local if no Redis is running
    # We check if it handles the 'no redis' case gracefully
    try:
        await manager.set("redis_test", "works", agent_name="test_script")
        val = manager.get("redis_test")
        print(f"✅ SUCCESS: Set/Get works with {manager.backend.__class__.__name__}. Value: {val}")
    except Exception as e:
        print(f"❌ FAILURE: Redis/Fallback failed: {e}")
    finally:
        await manager.close()


if __name__ == "__main__":
    asyncio.run(test_atomic_persistence())
    asyncio.run(test_redis_connection())
