import asyncio
import sys
import time

from src.shared_state import get_shared_state_manager


async def monitor_state():
    print("Monitoring process started...")
    sm = get_shared_state_manager()

    # Register a callback to see if notifications work
    def on_change(key, value, agent_name=None):
        print(f"NOTIFICATION: {key} changed to {value} by {agent_name}")

    sm.subscribe("*", on_change)

    print(f"Current state keys: {sm.keys()}")
    print("Waiting for changes (30 seconds)...")

    start_time = time.time()
    while time.time() - start_time < 30:
        # The watchdog should trigger load_sync automatically
        val = sm.get("test.realtime_key")
        if val:
            print(f"READ: test.realtime_key is {val}")
        await asyncio.sleep(2)


async def update_state():
    print("Update process starting in 5 seconds...")
    await asyncio.sleep(5)
    sm = get_shared_state_manager()

    for i in range(5):
        print(f"WRITING: test.realtime_key = {i}")
        await sm.set("test.realtime_key", i, agent_name="test_updater")
        await asyncio.sleep(3)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "update":
        asyncio.run(update_state())
    else:
        asyncio.run(monitor_state())
