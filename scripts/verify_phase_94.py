import asyncio
import uuid

import structlog

from src.agents.market_equilibrium import get_equilibrium_engine
from src.agents.market_models import OrderType, ResourceType
from src.agents.resource_trading import get_market_engine
from src.shared_state import get_shared_state_manager

logger = structlog.get_logger(__name__)


async def verify_phase_94():
    print("🚀 Starting Phase 94 Verification: Dynamic Market Equilibrium")

    market = get_market_engine()
    equilibrium = get_equilibrium_engine()
    state = get_shared_state_manager()

    # Use unique IDs for this test run to avoid noise
    test_id = str(uuid.uuid4())[:4]
    buyer_cpu = f"buyer_cpu_{test_id}"
    buyer_tok = f"buyer_tok_{test_id}"
    seller_cpu = f"seller_cpu_{test_id}"
    seller_tok = f"seller_tok_{test_id}"

    # 1. Setup Scenarios
    # Scenario A: Scarcity for CPU (More Demand than Supply)
    print("\n--- Scenario A: CPU Scarcity ---")
    await market.post_order(buyer_cpu, OrderType.BUY, ResourceType.CPU, 1000, 10.0)
    await market.post_order(seller_cpu, OrderType.SELL, ResourceType.CPU, 10, 5.0)

    # Scenario B: Surplus for Tokens (More Supply than Demand)
    print("--- Scenario B: Token Surplus ---")
    await market.post_order(seller_tok, OrderType.SELL, ResourceType.TOKENS, 5000, 0.1)
    await market.post_order(buyer_tok, OrderType.BUY, ResourceType.TOKENS, 50, 0.5)

    # 2. Run Analysis
    print("\n--- Running Equilibrium Analysis ---")
    analysis = await equilibrium.run_analysis()

    # 3. Verify Results
    cpu_data = analysis["resources"]["cpu"]
    token_data = analysis["resources"]["tokens"]

    print(f"📊 CPU Status: {cpu_data['status']} | EP: {cpu_data['equilibrium_price']}")
    print(f"📊 Token Status: {token_data['status']} | EP: {token_data['equilibrium_price']}")

    assert cpu_data["status"] == "scarcity", f"Expected CPU scarcity, got {cpu_data['status']}"
    assert token_data["status"] == "surplus", f"Expected Token surplus, got {token_data['status']}"
    assert cpu_data["equilibrium_price"] > 1.0, "CPU price should have increased"
    assert token_data["equilibrium_price"] < 1.0, "Token price should have decreased"

    # 4. Check Shared State Persistence
    stored_analysis = state.get("market:equilibrium")
    assert stored_analysis is not None, "Analysis should be stored in shared state"
    assert stored_analysis["global_index"] == analysis["global_index"]

    print("\n✨ PHASE 94 VALIDATED: Dynamic Market Equilibrium is fully operational.")


if __name__ == "__main__":
    asyncio.run(verify_phase_94())
