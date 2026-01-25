"""
Simulation script for Phase 80: Swarm-based Autonomous Economic Governance.
Validates budget allocation, transaction recording, and authorization checks.
"""

import asyncio

import structlog

from src.agents.economic_governance import get_economic_engine
from src.logging_config import configure_logging

# Configure logging
configure_logging()
logger = structlog.get_logger(__name__)


async def simulate_phase_80():
    logger.info("Starting Phase 80: Swarm-based Autonomous Economic Governance Simulation...")

    economic_engine = get_economic_engine()
    swarm_id = "finance_swarm"

    # Scenario 1: Allocate Budget
    logger.info("\n--- Scenario 1: Budget Allocation ---")
    await economic_engine.allocate_budget(swarm_id, 10.0)

    if swarm_id in economic_engine.budgets:
        logger.info(f"SUCCESS: Allocated 10.0 budget to '{swarm_id}'")
    else:
        logger.error("FAILURE: Budget allocation failed.")

    # Scenario 2: Record Transactions
    logger.info("\n--- Scenario 2: Recording Transactions ---")
    await economic_engine.record_transaction(swarm_id, 2.5)
    await economic_engine.record_transaction(swarm_id, 5.0)

    budget = economic_engine.budgets[swarm_id]
    if budget.spent == 7.5:
        logger.info(f"SUCCESS: Correctly tracked spending: {budget.spent}")
    else:
        logger.error(f"FAILURE: Spending tracking incorrect: {budget.spent}")

    # Scenario 3: Authorization Check (Allowed)
    logger.info("\n--- Scenario 3: Authorization (Allowed) ---")
    if await economic_engine.is_authorized(swarm_id, 1.0):
        logger.info("SUCCESS: Authorized operation within budget.")
    else:
        logger.error("FAILURE: Incorrectly blocked operation.")

    # Scenario 4: Authorization Check (Blocked)
    logger.info("\n--- Scenario 4: Authorization (Blocked) ---")
    if not await economic_engine.is_authorized(swarm_id, 5.0):
        logger.info("SUCCESS: Blocked operation exceeding budget.")
    else:
        logger.error("FAILURE: Failed to block operation exceeding budget.")

    # Scenario 5: Critical Limit Alert
    logger.info("\n--- Scenario 5: Critical Limit Alert ---")
    await economic_engine.record_transaction(swarm_id, 2.0)  # Total 9.5 / 10.0 = 95%
    # Log check (visual)

    logger.info("\nPhase 80 Simulation Completed.")


if __name__ == "__main__":
    asyncio.run(simulate_phase_80())
