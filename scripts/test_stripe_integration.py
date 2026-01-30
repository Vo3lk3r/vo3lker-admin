import asyncio

import structlog

from src.config import load_settings
from src.utils.stripe_client import get_stripe_client

# Configure logging
structlog.configure()
logger = structlog.get_logger()


async def test_stripe():
    settings = load_settings()
    if not settings.stripe_api_key:
        logger.error("No STRIPE_API_KEY found in settings. Skipping test.")
        return

    client = get_stripe_client()

    logger.info("Testing Stripe Balance Retrieval...")
    balance = await client.get_balance()
    if "error" in balance:
        logger.error(f"Balance check failed: {balance['error']}")
    else:
        logger.info("Successfully retrieved balance from Stripe.")
        # Note: We saw earlier that the restricted key might not have balance permissions,
        # but it should have customer permissions.

    logger.info("Testing Stripe Customer Creation...")
    customer = await client.create_customer(
        email="test_agent@vo3lkr.ai",
        name="Test Swarm Agent",
        metadata={"swarm_id": "test_swarm_001", "environment": "dev"},
    )

    if "id" in customer:
        logger.info(f"Successfully created customer: {customer['id']}")
        # Cleanup is usually not possible via API for customers in test mode easily without delete permission
    else:
        logger.error(f"Customer creation failed: {customer.get('error')}")


if __name__ == "__main__":
    asyncio.run(test_stripe())
