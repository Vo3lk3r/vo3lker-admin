import asyncio
import logging
import sys
from pathlib import Path

import pytest

# Add project root to sys.path
sys.path.append(str(Path(__file__).parent.parent))

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import AgentConfig
from src.agents.economic_governance import SwarmBudget, get_economic_engine
from src.agents.implementations import GeneralistAgent
from src.agents.resource_trading import OrderType, ResourceType, get_market_engine
from src.agents.service_discovery import get_discovery_engine
from src.governance.consensus import get_consensus_engine


@pytest.mark.asyncio
async def test_integrated_swarm_mesh_functionality():
    """
    Master Integration Test for Phase 89-92.
    Validates:
    1. Budget Management (90)
    2. Resource Trading (91)
    3. Service Discovery (92)
    4. Consensus (89)
    """

    # Engines
    economic = get_economic_engine()
    market = get_market_engine()
    discovery = get_discovery_engine()
    consensus = get_consensus_engine()

    logging.info(f"DEBUG TEST: discovery.memory ID: {id(discovery.memory)}")
    logging.info(f"DEBUG TEST: market.memory ID: {id(market.memory)}")

    if hasattr(discovery.memory, "vector_store"):
        logging.info(f"DEBUG TEST: discovery.memory.vector_store ID: {id(discovery.memory.vector_store)}")
    if hasattr(market.memory, "vector_store"):
        logging.info(f"DEBUG TEST: market.memory.vector_store ID: {id(market.memory.vector_store)}")
    orchestrator = AgentOrchestrator()

    print(f"DEBUG_ID: discovery.memory ID: {id(discovery.memory)}")
    print(f"DEBUG_ID: market.memory ID: {id(market.memory)}")

    if hasattr(discovery.memory, "local_manager"):
        print(f"DEBUG_ID: discovery.memory is Federated. local_manager ID: {id(discovery.memory.local_manager)}")
    if hasattr(market.memory, "local_manager"):
        print(f"DEBUG_ID: market.memory is Federated. local_manager ID: {id(market.memory.local_manager)}")

    swarm_a = "swarm_alpha"
    swarm_b = "swarm_beta"

    # --- PHASE 90: Budget Setup ---
    economic.budgets[swarm_a] = SwarmBudget(swarm_id=swarm_a, total_budget=1000.0, spent=100.0, last_transaction=None)
    economic.budgets[swarm_b] = SwarmBudget(swarm_id=swarm_b, total_budget=500.0, spent=50.0, last_transaction=None)

    # --- PHASE 92: Service Discovery ---
    # Swarm B registers a capability
    await discovery.register_capability(
        name="NeuralSynthesis",
        description="Complex pattern synthesis and generation",
        swarm_id=swarm_b,
        metadata={"cost_per_unit": 50},
    )

    # Swarm A discovers it
    providers = await discovery.find_providers("NeuralSynthesis")
    assert len(providers) >= 1
    assert any(p["swarm_id"] == swarm_b for p in providers)

    # --- PHASE 91: Resource Trading ---
    # Swarm A wants to buy 'Tokens' (simulated resource for NeuralSynthesis)
    # Swarm B sells it
    await market.post_order(swarm_b, OrderType.SELL, ResourceType.TOKENS, 10, 5.0)  # 10 units @ 5.0 = 50 total
    await market.post_order(swarm_a, OrderType.BUY, ResourceType.TOKENS, 10, 5.0)

    # Trigger matching
    await market.match_orders()

    # Verify trade in mesh
    # Manual check of the memory items to verify storage
    # In test mode, VectorStore.query() with empty string returns LATEST items.
    items = discovery.memory.search("", limit=100)
    logging.info(f"DEBUG: Found {len(items)} items in discovery.memory search('')")
    for i, item in enumerate(items):
        logging.info(f"DEBUG: Item {i}: content='{item.content[:50]}', metadata={item.metadata}")

    trade_executed = False
    logging.info(f"Debug: Scanning {len(items)} memory items for trade_execution...")
    for item in items:
        if item.metadata.get("type") == "trade_execution":
            trade_executed = True
            print(f"[OK] Found trade execution in mesh: {item.content}")
            break

    # Fallback: if search("") didn't find it, check if we can find it by keyword "TRADE"
    if not trade_executed:
        print("Debug: search('') failed, trying search('TRADE')...")
        items = discovery.memory.search("TRADE", limit=100)
        for item in items:
            if item.metadata.get("type") == "trade_execution":
                trade_executed = True
                print(f"[OK] Found trade execution in mesh via keyword: {item.content}")
                break

    if not trade_executed:
        print("[FAIL] Trade execution NOT found in mesh search results!")
        # Force list all items for debugging
        all_items = discovery.memory.search("", limit=20)
        for i, item in enumerate(all_items):
            print(f"Item {i}: type={item.metadata.get('type')} content={item.content[:50]}")

    assert trade_executed, "Trade execution record missing from Federated Mesh"

    # --- PHASE 89: Consensus ---
    # Propose a global policy update
    proposal_id = await consensus.propose(proposal_type="policy_update", content={"max_compute": 5000})
    assert proposal_id is not None

    # List proposals
    proposals = await consensus.list_proposals()
    assert any(p.id == proposal_id for p in proposals)

    # --- ORCHESTRATOR INTEGRATION ---
    # Register agent and check discovery mesh registration
    test_agent = GeneralistAgent(
        AgentConfig(name="MeshValidator", agent_type="generalist", goal="Validate mesh integrity")
    )
    orchestrator.register_agent("MeshValidator", test_agent)

    async def wait_for_provider(name: str, timeout_s: float = 5.0, interval_s: float = 0.2):
        deadline = asyncio.get_running_loop().time() + timeout_s
        providers = []
        while asyncio.get_running_loop().time() < deadline:
            providers = await discovery.find_providers(name)
            if providers:
                return providers
            await asyncio.sleep(interval_s)
        return providers

    # Verify auto-registration with retry to avoid flakiness under load
    mesh_providers = await wait_for_provider("MeshValidator")
    assert len(mesh_providers) >= 1

    print("\n[OK] PHASE 89-92 INTEGRATION VALIDATED")


if __name__ == "__main__":
    asyncio.run(test_integrated_swarm_mesh_functionality())
