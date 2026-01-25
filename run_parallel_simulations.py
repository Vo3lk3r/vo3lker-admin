import asyncio
import logging
import time

from simulate_infinite_synthesis import simulate_infinite_synthesis
from simulate_phase_68 import simulate_phase_68
from simulate_recursive_optimization import simulate_recursive_optimization

# Configure master logger
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)-8s] %(name)s - %(message)s")
logger = logging.getLogger("ParallelSimulations")


async def run_parallel():
    logger.info("🚀 Starting 3 complex simulations in parallel...")
    start_time = time.time()

    # Run all three simulations concurrently
    try:
        results = await asyncio.gather(
            simulate_infinite_synthesis(),
            simulate_recursive_optimization(),
            simulate_phase_68(),
            return_exceptions=True,
        )

        duration = time.time() - start_time
        logger.info(f"🏁 All simulations finished in {duration:.2f} seconds.")

        # Check results
        sim_names = ["Infinite Synthesis", "Recursive Optimization", "Phase 68"]
        for name, res in zip(sim_names, results, strict=False):
            if isinstance(res, Exception):
                logger.error(f"❌ {name} failed with error: {res}")
            else:
                logger.info(f"✅ {name} completed successfully.")

    except Exception as e:
        logger.error(f"🔥 Critical error during parallel execution: {e}")


if __name__ == "__main__":
    asyncio.run(run_parallel())
