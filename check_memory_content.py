import asyncio
import json

from src.memory.manager import get_memory_manager


async def check_memory():
    memory = get_memory_manager()
    print("Searching for 'training_result'...")
    results = memory.search("training_result", limit=10)
    print(f"Found {len(results)} results.")
    for i, res in enumerate(results):
        print(f"\n--- Result {i + 1} ---")
        print(f"Content: {res.content}")
        if "result_json" in res.metadata:
            try:
                result_data = json.loads(res.metadata["result_json"])
                print(f"Full Result: {json.dumps(result_data, indent=2)}")
            except Exception:
                print(f"Raw Result JSON: {res.metadata['result_json']}")


if __name__ == "__main__":
    asyncio.run(check_memory())
