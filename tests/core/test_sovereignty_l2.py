import os
from pathlib import Path

import pytest

from src.agents.sovereignty_agent import SovereigntyAgent
from src.sovereignty_engine import get_sovereignty_engine, reset_sovereignty_engine

MESH_PATH = Path("config/sovereign_mesh.json")


@pytest.fixture(autouse=True)
def cleanup_mesh():
    """Cleanup mesh before and after each test."""
    reset_sovereignty_engine()
    if MESH_PATH.exists():
        os.remove(MESH_PATH)
    yield
    reset_sovereignty_engine()
    if MESH_PATH.exists():
        os.remove(MESH_PATH)


@pytest.mark.asyncio
async def test_l2_mesh_integrity():
    engine = get_sovereignty_engine()
    # Should start with genesis block
    assert len(engine.mesh.chain) == 1
    assert engine.mesh.chain[0].index == 0

    # Update policy should add a block
    await engine.update_swarm_policy("l2_test_swarm", {"mode": "l2_test"})
    assert len(engine.mesh.chain) == 2
    assert engine.mesh.chain[1].index == 1
    assert engine.mesh.chain[1].previous_hash == engine.mesh.chain[0].hash

    # Anchor state should add multiple blocks (one per engine)
    states = {"engine_a": {"data": 1}, "engine_b": {"data": 2}}
    await engine.anchor_global_state(states)
    # 2 + 2 new blocks = 4
    assert len(engine.mesh.chain) == 4
    assert engine.mesh.state_roots["engine_a"] is not None
    assert engine.mesh.state_roots["engine_b"] is not None


@pytest.mark.asyncio
async def test_sovereignty_agent_l2_verification():
    agent = SovereigntyAgent()
    swarm_id = "l2_agent_swarm"

    # 1. Update via agent
    await agent.run(
        {"action": "update_policy", "swarm_id": swarm_id, "details": {"new_policy": {"allowed_actions": ["l2_action"]}}}
    )

    # 2. Verify governance
    result = await agent.run({"action": "verify_governance", "swarm_id": swarm_id})

    assert result.status == "success"
    assert result.output["status"] == "verified"
    assert result.output["l2_details"]["block_height"] > 1
    assert result.output["l2_details"]["policy_verifiable"] is True
