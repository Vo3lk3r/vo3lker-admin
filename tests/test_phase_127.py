import asyncio
import shutil
from pathlib import Path

import pytest

import src.governance.eval_mesh as eval_mesh_module
from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import Agent, AgentConfig, AgentResult
from src.governance.eval_mesh import get_eval_mesh


@pytest.fixture(autouse=True)
def reset_eval_mesh():
    """Reset evaluation mesh state before each test."""
    # Reset the global counter
    eval_mesh_module._eval_counter = 0
    # Reset the singleton
    if hasattr(get_eval_mesh, "_instance"):
        delattr(get_eval_mesh, "_instance")
    # Clean up test data
    eval_dir = Path("data/eval_mesh")
    if eval_dir.exists():
        shutil.rmtree(eval_dir)
    yield
    # Cleanup after test as well
    eval_mesh_module._eval_counter = 0
    if hasattr(get_eval_mesh, "_instance"):
        delattr(get_eval_mesh, "_instance")


class MockAgent(Agent):
    async def run(self, input_data: any) -> AgentResult:
        return AgentResult(
            agent_name=self.config.name, status="success", output={"result": "mock_success"}, duration_seconds=0.1
        )


@pytest.mark.asyncio
async def test_phase_127_evaluation_recording():
    print("\n--- Testing Phase 127: Federated Evaluation Mesh ---")

    mesh = get_eval_mesh()

    # 1. Submit manual evaluations
    await mesh.submit_evaluation(
        target_agent="agent_a", evaluator_agent="agent_b", score=0.9, feedback="Excellent work on data processing."
    )

    await mesh.submit_evaluation(
        target_agent="agent_a", evaluator_agent="agent_c", score=0.7, feedback="Good, but could be faster."
    )

    # 2. Check reputation
    rep = mesh.get_agent_reputation("agent_a")
    print(f"Agent A Reputation: {rep}")

    assert rep["count"] == 2
    assert abs(rep["avg_score"] - 0.8) < 0.001

    # 3. Check top agents
    top = mesh.get_top_agents()
    print(f"Top Agents: {top}")
    assert top[0][0] == "agent_a"
    assert top[0][1] == 0.8


@pytest.mark.asyncio
async def test_phase_127_orchestrator_integration(monkeypatch):
    print("\n--- Testing Phase 127: Orchestrator Integration ---")

    # Ensure test mode to avoid real LLM calls if possible
    monkeypatch.setenv("VO3LK3R_TEST_MODE", "1")
    monkeypatch.setenv("VO3LK3R_DISABLE_SPECULATION", "1")
    monkeypatch.setenv("VO3LK3R_FORCE_GOVERNANCE", "1")

    orchestrator = AgentOrchestrator(max_workers=1)

    # Register a mock agent
    agent_name = "eval_test_agent"
    config = AgentConfig(name=agent_name, agent_type="test", goal="Test evaluation")
    orchestrator.register_agent(agent_name, MockAgent(config))

    # Run a workflow
    await orchestrator.run_workflow(workflow=[agent_name], initial_state={"test": "data"})

    # Wait a bit for background tasks
    await asyncio.sleep(0.5)

    # Check if evaluation was recorded
    mesh = get_eval_mesh()
    rep = mesh.get_agent_reputation(agent_name)
    print(f"Orchestrator Integration Reputation: {rep}")

    assert rep["count"] >= 1
    assert rep["avg_score"] == 1.0  # Default success score

    # Verify files exist
    assert Path("data/eval_mesh/evaluations.json").exists()
    assert Path("data/eval_mesh/reputation.json").exists()

    print("SUCCESS: Federated Evaluation Mesh verified!")
