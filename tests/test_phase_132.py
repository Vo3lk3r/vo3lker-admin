import os

import pytest

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import AgentConfig
from src.agents.implementations import GeneralistAgent


@pytest.mark.asyncio
async def test_phase_132_sub_swarm_synthesis():
    """
    Test Phase 132: Autonomous Sub-Swarm Synthesis.
    Verifies that the orchestrator triggers sub-swarm synthesis for complex tasks.
    """
    os.environ["VO3LK3R_TEST_MODE"] = "1"
    os.environ["VO3LK3R_ALLOW_SUB_SWARM"] = "1"

    # Setup Orchestrator
    orchestrator = AgentOrchestrator(max_workers=5)

    # Register a primary agent
    primary_config = AgentConfig(name="primary_agent", agent_type="generalist", goal="Coordinate")
    primary_agent = GeneralistAgent(primary_config)
    orchestrator.register_agent("primary_agent", primary_agent)

    # Define a complex task that should trigger synthesis (mocked in manager)
    initial_state = {"task": "Complex research and reporting task"}

    # Run workflow
    result = await orchestrator.run_workflow(workflow=["primary_agent"], initial_state=initial_state)

    # Verify success
    assert result.success

    # Verify that sub-swarm agents were synthesized and executed
    # In our mock, it should create TestSwarm_test_agent_1 and TestSwarm_test_agent_2
    execution_order = result.execution_order
    assert "primary_agent" in execution_order
    assert "TestSwarm_test_agent_1" in execution_order
    assert "TestSwarm_test_agent_2" in execution_order

    # Check if they are registered in the orchestrator
    assert "TestSwarm_test_agent_1" in orchestrator._agents
    assert "TestSwarm_test_agent_2" in orchestrator._agents

    print(f"Workflow execution order: {execution_order}")
