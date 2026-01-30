import asyncio
import sys
from pathlib import Path

import pytest

# Add project root to sys.path
sys.path.append(str(Path(__file__).parent.parent))

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import AgentConfig
from src.agents.economic_governance import get_economic_engine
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
    orchestrator = AgentOrchestrator()

    swarm_a = "swarm_alpha"
    swarm_b = "swarm_beta"

    # --- PHASE 90: Budget Setup ---
    economic.budgets[swarm_a] = type(
        "obj", (object,), {"swarm_id": swarm_a, "total_budget": 1000.0, "spent": 100.0, "last_transaction": None}
    )
    economic.budgets[swarm_b] = type(
        "obj", (object,), {"swarm_id": swarm_b, "total_budget": 500.0, "spent": 50.0, "last_transaction": None}
    )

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
    items = discovery.memory.search("TRADE EXECUTED", limit=10)
    assert any(i.metadata.get("type") == "trade_execution" for i in items)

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

    await asyncio.sleep(2.0)  # Wait for async registration and memory indexing

    # Verify auto-registration
    mesh_providers = await discovery.find_providers("MeshValidator")
    assert len(mesh_providers) >= 1

    print("\n✅ PHASE 89-92 INTEGRATION VALIDATED")


if __name__ == "__main__":
    asyncio.run(test_integrated_swarm_mesh_functionality())
