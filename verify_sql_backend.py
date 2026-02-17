import asyncio
import os
import sys
from pathlib import Path

# Add project root to sys.path
project_root = Path(__file__).parent.resolve()
if str(project_root) not in sys.path:
    sys.path.append(str(project_root))

from src.shared_state import get_shared_state_manager, reset_shared_state_singleton  # noqa: E402


async def test_sql_backend():
    print("\n--- SQL Backend Diagnostic ---")

    # Force SQL backend
    os.environ["VO3LK3R_STATE_BACKEND"] = "sql"
    reset_shared_state_singleton()

    manager = get_shared_state_manager()
    print(f"Active Backend: {manager.backend.__class__.__name__}")

    if manager.backend.__class__.__name__ != "SQLBackend":
        print("❌ FAILURE: SQLBackend could not be initialized.")
        return False

    try:
        # Test Set
        test_key = "test.sql.sync"
        test_val = {"status": "active", "timestamp": "2026-02-13T02:00:00"}
        print(f"Setting key '{test_key}'...")
        await manager.set(test_key, test_val)

        # Test Get
        print(f"Retrieving key '{test_key}'...")
        retrieved = await manager.get(test_key)

        if retrieved == test_val:
            print(f"✅ SUCCESS: SQL set/get verified: {retrieved}")
        else:
            print(f"❌ FAILURE: Data mismatch. Expected {test_val}, got {retrieved}")
            return False

        # Test Keys
        keys = await manager.keys()
        print(f"Available keys: {keys}")
        if test_key in keys:
            print("✅ SUCCESS: Key listing verified.")
        else:
            print("❌ FAILURE: Key not found in keys list.")
            return False

        return True
    except Exception as e:
        print(f"❌ ERROR: SQL Backend test failed with exception: {e}")
        import traceback

        traceback.print_exc()
        return False
    finally:
        await manager.close()


if __name__ == "__main__":
    asyncio.run(test_sql_backend())
