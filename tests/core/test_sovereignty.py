import os
from pathlib import Path

import pytest

from src.agents.sovereignty_agent import SovereigntyAgent
from src.sovereignty_engine import get_sovereignty_engine

POLICIES_PATH = Path("config/swarm_policies.json")


@pytest.fixture(autouse=True)
def cleanup_policies():
    """Cleanup policies before and after each test."""
    if POLICIES_PATH.exists():
        os.remove(POLICIES_PATH)
    yield
    if POLICIES_PATH.exists():
        os.remove(POLICIES_PATH)


@pytest.mark.asyncio
async def test_sovereignty_engine_policy_management():
    engine = get_sovereignty_engine()
    swarm_id = "test_swarm_engine"

    # 1. Get default policy
    policy = await engine.get_swarm_policy(swarm_id)
    assert policy["governance_mode"] == "autonomous"

    # 2. Update policy
    new_policy = {"governance_mode": "restricted", "allowed_actions": ["read"]}
    success = await engine.update_swarm_policy(swarm_id, new_policy)
    assert success is True

    # 3. Verify update
    updated_policy = await engine.get_swarm_policy(swarm_id)
    assert updated_policy["governance_mode"] == "restricted"


@pytest.mark.asyncio
async def test_sovereignty_agent_validation():
    agent = SovereigntyAgent()
    swarm_id = "test_swarm_agent"

    # 1. Test autonomy check
    input_check = {"action": "check_autonomy", "swarm_id": swarm_id}
    result = await agent.run(input_check)
    assert result.status == "success"
    assert result.output["status"] == "autonomous"

    # 2. Test action validation (should be allowed for tool_use)
    input_validate = {"action": "validate_action", "swarm_id": swarm_id, "details": {"target_action": "tool_use"}}
    result_validate = await agent.run(input_validate)
    assert result_validate.status == "success"
    assert result_validate.output["decision"] == "allowed"

    # 3. Test blocked action
    input_blocked = {
        "action": "validate_action",
        "swarm_id": swarm_id,
        "details": {"target_action": "forbidden_action"},
    }
    result_blocked = await agent.run(input_blocked)
    assert result_blocked.output["decision"] == "blocked"


@pytest.mark.asyncio
async def test_sovereignty_agent_policy_update():
    agent = SovereigntyAgent()
    swarm_id = "policy_update_swarm"

    # Update policy via agent
    input_update = {
        "action": "update_policy",
        "swarm_id": swarm_id,
        "details": {"new_policy": {"governance_mode": "manual", "allowed_actions": ["shutdown"]}},
    }
    result = await agent.run(input_update)
    assert result.status == "success"
    assert result.output["status"] == "success"

    # Verify via check_autonomy
    input_check = {"action": "check_autonomy", "swarm_id": swarm_id}
    result_check = await agent.run(input_check)
    assert result_check.output["policy_summary"]["mode"] == "manual"
