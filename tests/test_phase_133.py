import asyncio
import os
import time

import pytest

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import AgentConfig
from src.agents.implementations import GeneralistAgent
from src.agents.neural_sync import NeuralState, get_neural_sync_engine
from src.memory.manager import get_memory_manager


@pytest.mark.asyncio
async def test_phase_133_neural_synchronization():
    """
    Test Phase 133: Cross-Swarm Neural Synchronization.
    Verifies that swarm states are broadcasted and retrieved as context.
    """
    os.environ["VO3LK3R_TEST_MODE"] = "1"
    os.environ["VO3LK3R_FORCE_GOVERNANCE"] = "1"

    # 1. Setup Orchestrator
    orchestrator = AgentOrchestrator(max_workers=5)
    memory = get_memory_manager()
    memory.clear()  # Start clean

    # 2. Register an agent with a swarm tag
    config = AgentConfig(name="swarm_agent_1", agent_type="specialist", goal="Task A", tags={"swarm": "AlphaSwarm"})
    agent = GeneralistAgent(config)
    orchestrator.register_agent("swarm_agent_1", agent)

    # 3. Run workflow to trigger broadcast
    result = await orchestrator.run_workflow(workflow=["swarm_agent_1"], initial_state={"task": "First task"})
    assert result.success

    # Give a small delay for background task
    for _ in range(10):
        await asyncio.sleep(0.2)
        items = memory.search("TYPE: neural_state", limit=1)
        if len(items) > 0:
            break

    # 4. Verify memory contains the neural state
    assert len(items) > 0
    assert items[0].metadata["swarm_id"] == "AlphaSwarm"

    # 5. Verify retrieval of context
    sync_engine = get_neural_sync_engine()
    states = await sync_engine.get_relevant_neural_context("First task")
    assert len(states) > 0
    assert states[0].swarm_id == "AlphaSwarm"

    print(f"Verified neural state broadcast for {states[0].swarm_id}")


@pytest.mark.asyncio
async def test_phase_133_neural_insight_synthesis():
    """
    Test Phase 133: Neural Insight Synthesis.
    Verifies that collective insights can be generated from synced states.
    """
    os.environ["VO3LK3R_TEST_MODE"] = "1"
    os.environ["VO3LK3R_FORCE_GOVERNANCE"] = "1"
    sync_engine = get_neural_sync_engine()

    # Manually add a state for testing
    state = NeuralState(
        swarm_id="BetaSwarm",
        goal="Research",
        patterns=["web_search", "summarization"],
        success_rate=0.95,
        avg_latency=12.5,
        config_snapshot={},
        timestamp=time.time(),
    )
    await sync_engine.broadcast_swarm_state(state)

    # Synthesize insight
    insight = await sync_engine.synthesize_collective_insight("Research")
    assert insight is not None
    assert len(insight) > 0

    print(f"Synthesized insight: {insight[:100]}...")
