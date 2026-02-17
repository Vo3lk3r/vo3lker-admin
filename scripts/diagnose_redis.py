import asyncio
import os
import sys

# Add current directory to path
sys.path.append(os.getcwd())

from src.shared_state import get_shared_state_manager


async def check_redis():
    print("\n--- Redis Connection Diagnostic ---")
    os.environ["USE_REDIS"] = "true"
    manager = get_shared_state_manager()

    print(f"Active Backend: {manager.backend.__class__.__name__}")

    if manager.backend.__class__.__name__ == "RedisBackend":
        print(f"Redis URL: {manager.backend.redis_url}")
        is_healthy = await manager.backend.check_health()
        if is_healthy:
            print("✅ SUCCESS: Redis is reachable and healthy.")
        else:
            print("❌ FAILURE: Redis backend initialized but health check failed.")
    else:
        print("⚠️ WARNUNG: RedisBackend could not be initialized (likely fallback to InMemory).")

    await manager.close()


if __name__ == "__main__":
    asyncio.run(check_redis())
