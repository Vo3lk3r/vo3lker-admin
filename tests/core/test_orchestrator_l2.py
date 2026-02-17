import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import Agent, AgentConfig
from src.governance.budget_auditor import get_budget_auditor
from src.sovereignty_engine import get_sovereignty_engine


class MockAgent(Agent):
    async def _execute(self, input_data):
        return {"status": "success", "data": "mock_data"}


@pytest.fixture
def orchestrator():
    return AgentOrchestrator()


@pytest.fixture
def sovereignty_engine():
    engine = get_sovereignty_engine()
    # Reset mesh for testing
    engine.mesh_path = Path("config/test_orchestrator_mesh.json")
    if engine.mesh_path.exists():
        engine.mesh_path.unlink()
    from src.sovereignty_engine import DecentralizedSovereignMesh

    engine.mesh = DecentralizedSovereignMesh(engine.mesh_path)
    return engine


@pytest.mark.asyncio
async def test_orchestrator_l2_blocking(orchestrator, sovereignty_engine):
    # Disable test mode for L2 check validation
    original_test_mode = os.environ.get("VO3LK3R_TEST_MODE")
    os.environ["VO3LK3R_TEST_MODE"] = "0"

    try:
        agent_name = "restricted_agent"
        agent = MockAgent(AgentConfig(name=agent_name, agent_type="mock", goal="test goal"))
        orchestrator.register_agent(agent_name, agent)
        await get_budget_auditor().economic_engine.allocate_budget(agent_name, 10.0)
        orchestrator.adversarial_guard.scan = AsyncMock(
            return_value=SimpleNamespace(is_safe=True, threat_level=0.0, reasoning="")
        )

        # Set a policy that does NOT allow 'agent_execution'
        await sovereignty_engine.update_swarm_policy(
            agent_name, {"allowed_actions": ["some_other_action"], "max_tokens_per_run": 1000}
        )

        result = await orchestrator.run_workflow(workflow=[agent_name])

        assert result.success is False
        assert agent_name in result.agent_results
        assert result.agent_results[agent_name].status == "failure"
        assert "L2 Sovereign Governance blocked execution" in result.agent_results[agent_name].error
    finally:
        if original_test_mode is not None:
            os.environ["VO3LK3R_TEST_MODE"] = original_test_mode
        else:
            del os.environ["VO3LK3R_TEST_MODE"]


@pytest.mark.asyncio
async def test_orchestrator_l2_allowing(orchestrator, sovereignty_engine):
    # Disable test mode for L2 check validation
    original_test_mode = os.environ.get("VO3LK3R_TEST_MODE")
    os.environ["VO3LK3R_TEST_MODE"] = "0"

    try:
        agent_name = "allowed_agent"
        agent = MockAgent(AgentConfig(name=agent_name, agent_type="mock", goal="test goal"))
        orchestrator.register_agent(agent_name, agent)
        await get_budget_auditor().economic_engine.allocate_budget(agent_name, 10.0)
        orchestrator.adversarial_guard.scan = AsyncMock(
            return_value=SimpleNamespace(is_safe=True, threat_level=0.0, reasoning="")
        )

        # Set a policy that ALLOWS 'agent_execution'
        await sovereignty_engine.update_swarm_policy(
            agent_name, {"allowed_actions": ["agent_execution", "tool_use"], "max_tokens_per_run": 5000}
        )

        result = await orchestrator.run_workflow(workflow=[agent_name])

        assert result.success is True
        assert agent_name in result.agent_results
        assert result.agent_results[agent_name].status == "success"
    finally:
        if original_test_mode is not None:
            os.environ["VO3LK3R_TEST_MODE"] = original_test_mode
        else:
            del os.environ["VO3LK3R_TEST_MODE"]


@pytest.fixture(autouse=True)
def cleanup():
    yield
    test_mesh = Path("config/test_orchestrator_mesh.json")
    if test_mesh.exists():
        test_mesh.unlink()
