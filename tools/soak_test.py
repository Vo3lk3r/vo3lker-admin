import argparse
import asyncio
import os
import time

from src.context_provider import get_context_provider


async def _run_iteration(iteration: int, task_count: int) -> None:
    provider = get_context_provider()
    query = f"soak iteration {iteration}"

    async def _task(idx: int):
        await provider.get_context(query, limit=2, agent_name="GeneralistAgent")
        await asyncio.sleep(0.01)

    tasks = [asyncio.create_task(_task(i)) for i in range(task_count)]
    await asyncio.gather(*tasks, return_exceptions=True)


async def main() -> int:
    parser = argparse.ArgumentParser(description="Lightweight soak test runner.")
    parser.add_argument("--iterations", type=int, default=20)
    parser.add_argument("--task-count", type=int, default=10)
    parser.add_argument("--sleep", type=float, default=0.1)
    args = parser.parse_args()

    if os.getenv("VO3LK3R_RUN_STRESS") != "1":
        print("Set VO3LK3R_RUN_STRESS=1 to run soak tests.")
        return 0

    start = time.time()
    for i in range(args.iterations):
        await _run_iteration(i, args.task_count)
        await asyncio.sleep(args.sleep)
    duration = time.time() - start
    print(f"Soak test complete: {args.iterations} iterations in {duration:.2f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
