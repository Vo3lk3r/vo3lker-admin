from fastapi import APIRouter

from src.agents.economic_governance import get_economic_engine
from src.agents.market_equilibrium import get_equilibrium_engine
from src.agents.neural_evolution import get_neural_engine
from src.agents.resource_trading import get_market_engine
from src.governance.consensus import get_consensus_engine
from src.memory.manager import get_memory_manager
from src.sovereignty_engine import get_sovereignty_engine

router = APIRouter(prefix="/governance", tags=["governance"])


@router.get("/sovereignty/status")
async def get_sovereignty_status():
    """Returns the current status of the L2 Sovereign Mesh."""
    engine = get_sovereignty_engine()

    # Get chain overview
    chain_summary = [
        {
            "index": block.index,
            "timestamp": block.timestamp,
            "hash": block.hash,
            "tx_count": len(block.transactions),
            "type": block.transactions[0]["type"] if block.transactions else "EMPTY",
        }
        for block in engine.mesh.chain[-10:]  # Last 10 blocks
    ]

    return {
        "chain_height": len(engine.mesh.chain),
        "latest_hash": engine.mesh.chain[-1].hash,
        "recent_blocks": chain_summary,
        "policies_count": len(engine.mesh.policies),
        "state_roots": engine.mesh.state_roots,
    }


@router.get("/economic/status")
async def get_economic_status():
    """Returns the current economic status of the ecosystem."""
    economic = get_economic_engine()

    # Force a sync to get latest from mesh
    await economic.sync_with_mesh()

    # Get total ecosystem spend
    total_spent = 0.0
    memory = get_memory_manager()
    items = memory.search("", limit=100)
    for item in items:
        if item.metadata.get("type") == "budget_shard":
            total_spent += item.metadata.get("spent", 0.0)

    return {
        "repo_name": economic.repo_name,
        "global_cap": economic.global_cap,
        "total_ecosystem_spent": total_spent,
        "local_budgets": [
            {
                "swarm_id": b.swarm_id,
                "total_budget": b.total_budget,
                "spent": b.spent,
                "usage_pct": (b.spent / b.total_budget * 100) if b.total_budget > 0 else 0,
                "last_transaction": b.last_transaction,
            }
            for b in economic.budgets.values()
        ],
    }


@router.get("/market/status")
async def get_market_status():
    """Returns open orders and recent trades from the marketplace."""
    get_market_engine()
    memory = get_memory_manager()

    # 1. Get open orders from mesh
    all_items = memory.search("", limit=100)
    open_orders = [
        {
            "id": i.metadata.get("order_id"),
            "swarm_id": i.metadata.get("swarm_id"),
            "repo": i.metadata.get("repo"),
            "type": i.metadata.get("order_type"),
            "resource": i.metadata.get("resource"),
            "amount": i.metadata.get("amount"),
            "price": i.metadata.get("price"),
            "timestamp": i.metadata.get("timestamp"),
        }
        for i in all_items
        if i.metadata.get("type") == "market_order" and i.metadata.get("status") == "open"
    ]

    # 2. Get recent trades
    recent_trades = [
        {"content": i.content, "timestamp": i.metadata.get("timestamp"), "repo": i.metadata.get("repo")}
        for i in all_items
        if i.metadata.get("type") == "trade_execution"
    ]

    return {
        "open_orders": open_orders,
        "recent_trades": recent_trades[:10],  # Top 10 recent
    }


@router.get("/market/equilibrium")
async def get_market_equilibrium():
    """Returns the latest market equilibrium analysis."""
    equilibrium = get_equilibrium_engine()

    # Ensure at least one analysis has run
    state_manager = equilibrium.state
    data = state_manager.get("market:equilibrium")

    if not data:
        data = await equilibrium.run_analysis()

    return data


@router.get("/consensus/proposals")
async def get_proposals():
    """Returns active and past consensus proposals."""
    consensus = get_consensus_engine()
    proposals = await consensus.list_proposals()

    return {
        "proposals": [
            {
                "id": p.id,
                "title": p.type.replace("_", " ").title(),
                "status": p.status.value if hasattr(p.status, "value") else p.status,
                "creator": p.initiator_repo,
                "approvals": sum(1 for v in p.votes.values() if v is True),
                "rejections": sum(1 for v in p.votes.values() if v is False),
            }
            for p in proposals
        ]
    }


@router.get("/discovery/capabilities")
async def get_capabilities():
    """Returns all registered capabilities in the mesh."""
    memory = get_memory_manager()
    items = memory.search("", limit=100)

    caps = []
    seen = set()
    for item in items:
        if item.metadata.get("type") == "capability_registration":
            name = item.metadata.get("capability_name")
            swarm = item.metadata.get("swarm_id")
            repo = item.metadata.get("repo_name")
            key = f"{repo}:{swarm}:{name}"

            if key not in seen:
                caps.append(
                    {
                        "name": name,
                        "swarm_id": swarm,
                        "repo": repo,
                        "version": item.metadata.get("version"),
                        "last_seen": item.metadata.get("last_seen"),
                        "description": item.content.split(" - ")[1].split(" (Provider:")[0]
                        if " - " in item.content
                        else "",
                    }
                )
                seen.add(key)

    return {"capabilities": caps}


@router.get("/auctions/active")
async def get_active_auctions():
    """Returns all active auctions in the mesh."""
    memory = get_memory_manager()
    items = memory.search("AUCTION", limit=100)

    auctions = []
    for item in items:
        if item.metadata.get("type") == "auction_start":
            auctions.append(
                {
                    "id": item.metadata.get("auction_id"),
                    "capability": item.metadata.get("capability"),
                    "swarm_id": item.metadata.get("swarm_id"),
                    "repo": item.metadata.get("repo"),
                    "min_bid": item.metadata.get("min_bid"),
                    "expires_at": item.metadata.get("expires_at"),
                    "status": "active",
                }
            )

    return {"auctions": auctions}


@router.get("/sla/agreements")
async def get_sla_agreements():
    """Returns active and recent service agreements from the mesh."""
    memory = get_memory_manager()
    memory.search("ssa_event", limit=100)

    agreements = []
    # Using memory search for events, but in a real system we'd query the shared state
    # For the dashboard, we'll fetch from shared state via the engine
    from src.shared_state import get_shared_state_manager

    state = get_shared_state_manager()

    # Simple scan of state for sla:agreement:*
    # Note: This is efficient enough for a demo/setup-check
    all_keys = state.keys()
    for key in all_keys:
        if key.startswith("sla:agreement:"):
            agreements.append(state.get(key))

    return {"agreements": agreements}


@router.get("/neural/status")
async def get_neural_status():
    """Returns the current neural architecture status."""
    engine = get_neural_engine()
    # Trigger analysis to have fresh data
    await engine.analyze_and_evolve()
    state = await engine.get_state()

    # Format for frontend
    return {
        "generation": state.generation,
        "global_intelligence_score": state.global_intelligence_score,
        "active_proposals": [
            {
                "id": p.id,
                "target": p.target_swarm,
                "issue": p.issue_detected,
                "change": p.proposed_change,
                "confidence": p.confidence_score,
                "status": p.status,
            }
            for p in state.active_proposals
        ],
        "history": state.evolution_history,
    }


@router.post("/neural/apply/{proposal_id}")
async def apply_neural_proposal(proposal_id: str):
    """Applies a specific neural optimization proposal."""
    engine = get_neural_engine()
    success = await engine.apply_proposal(proposal_id)
    return {"success": success}
