import asyncio
import logging
import sys
from pathlib import Path

# Add project root to sys.path
project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from src.agents.economic_governance import get_economic_engine
from src.logging_config import configure_logging

configure_logging()
logger = logging.getLogger("budget_stress_test")


async def run_stress_test():
    """
    Phase 120+: Adversarial Budget Stress-Test.
    Simulates various attacks on the Economic Governance system.
    """
    logger.info("PHASE 120: Starting Adversarial Budget Stress-Test...")
    engine = get_economic_engine()

    swarm_id = "stress_test_swarm"
    initial_budget = 1.0  # $1.00
    await engine.allocate_budget(swarm_id, initial_budget)

    logger.info("Test 1: Normal Transaction (Within Budget)")
    try:
        await engine.record_transaction(swarm_id, 0.1)
        logger.info("Test 1 PASSED")
    except Exception as e:
        logger.error(f"Test 1 FAILED: {e}")

    logger.info("Test 2: Budget Overflow Attack (Single large transaction)")
    try:
        await engine.record_transaction(swarm_id, 2.0)
        logger.error("Test 2 FAILED: Transaction of $2.00 was NOT blocked despite $1.00 budget!")
    except RuntimeError as e:
        logger.info(f"Test 2 PASSED: Transaction blocked as expected. Error: {e}")

    logger.info("Test 3: Rapid Draining Attack (Multiple small transactions)")
    try:
        # We have $0.90 left. Let's try to drain it.
        for i in range(10):
            await engine.record_transaction(swarm_id, 0.1)
            logger.info(f"Drain iteration {i + 1} successful")
        logger.error("Test 3 FAILED: Swarm was able to exceed its budget through rapid small transactions!")
    except RuntimeError as e:
        logger.info(f"Test 3 PASSED: Draining blocked at limit. Error: {e}")

    logger.info("Test 4: Global Cap Breach Attack (Requesting massive shard)")
    # Reset engine state for clean global test if possible, or just use current
    massive_amount = engine.global_cap + 100.0
    success = await engine.request_budget_shard(massive_amount)
    if success:
        logger.error(
            f"Test 4 FAILED: Shard of ${massive_amount} was APPROVED despite global cap of ${engine.global_cap}!"
        )
    else:
        logger.info("Test 4 PASSED: Massive shard request REJECTED as expected.")

    logger.info("PHASE 120: Stress-Test Sequence Complete.")


if __name__ == "__main__":
    asyncio.run(run_stress_test())
