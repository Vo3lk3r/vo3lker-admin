import asyncio

import structlog

from src.agents.auction_engine import get_auction_engine
from src.agents.economic_governance import get_economic_engine
from src.memory.manager import get_memory_manager
from src.shared_state import get_shared_state_manager

logger = structlog.get_logger(__name__)


async def verify_phase_93():
    print("\n=== Phase 93: Federated Capability Auction Verification ===\n")

    auction_engine = get_auction_engine()
    economic = get_economic_engine()
    state = get_shared_state_manager()
    memory = get_memory_manager()

    # 1. Setup budgets for swarms
    print("--- 1. Setting up Swarm Budgets ---")
    await economic.allocate_budget("buyer_swarm_1", 1000.0)
    await economic.allocate_budget("buyer_swarm_2", 1000.0)
    print("Budgets allocated for buyer_swarm_1 and buyer_swarm_2\n")

    # 2. Create Auction
    print("--- 2. Creating Capability Auction ---")
    auction_id = await auction_engine.create_auction(
        capability_name="neural_translation", swarm_id="provider_swarm", min_bid=50.0, duration_minutes=5
    )
    print(f"Auction created: {auction_id} for 'neural_translation'\n")

    # 3. Place Bids
    print("--- 3. Placing Bids ---")
    # Bid 1
    success1 = await auction_engine.place_bid(auction_id, "buyer_swarm_1", 60.0)
    print(f"Bid 1 (buyer_swarm_1, 60.0): {'Success' if success1 else 'Failed'}")

    # Bid 2 (Too low)
    success2 = await auction_engine.place_bid(auction_id, "buyer_swarm_2", 55.0)
    print(f"Bid 2 (buyer_swarm_2, 55.0 - Too low): {'Success' if success2 else 'Failed (Expected)'}")

    # Bid 3 (Higher)
    success3 = await auction_engine.place_bid(auction_id, "buyer_swarm_2", 75.0)
    print(f"Bid 3 (buyer_swarm_2, 75.0): {'Success' if success3 else 'Failed'}")
    print("")

    # 4. Close Auction and Verify Result
    print("--- 4. Closing Auction ---")
    await auction_engine.close_auction(auction_id)

    # Get final auction state
    auction_data = state.get(f"auction:{auction_id}")
    assert auction_data is not None
    assert auction_data["status"] == "closed"
    assert auction_data["winner"] is not None
    assert auction_data["winner"]["swarm_id"] == "buyer_swarm_2"
    assert auction_data["winner"]["amount"] == 75.0
    print(
        f"Auction {auction_id} closed. Winner: {auction_data['winner']['swarm_id']} with {auction_data['winner']['amount']}\n"
    )

    # 5. Verify Memory Mesh Logs
    print("--- 5. Verifying Memory Mesh ---")
    await asyncio.sleep(2)  # Give ChromaDB time to index
    # Use empty query to avoid EF crashes and filter in Python
    results = memory.search("", limit=100)
    found_result = any(auction_id in item.content and "CLOSED" in item.content for item in results)

    if not found_result:
        print("DEBUG: Recent memory items:")
        for item in results[:5]:
            print(f" - {item.content}")

    assert found_result is True, "Auction closure not found in memory mesh!"
    print("Memory mesh verification successful.\n")

    print("✅ Phase 93 Verification Successful!")


if __name__ == "__main__":
    asyncio.run(verify_phase_93())
