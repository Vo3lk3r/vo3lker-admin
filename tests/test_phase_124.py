import asyncio
from pathlib import Path

import pytest

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import Agent, AgentConfig, AgentResult
from src.agents.doc_synthesis import get_doc_synthesis_engine


class MockAgent(Agent):
    async def run(self, input_data: dict) -> AgentResult:
        return AgentResult(status="success", output="Documentation test completed.", agent_name=self.config.name)


@pytest.mark.asyncio
async def test_phase_124_doc_synthesis():
    print("\n--- Testing Phase 124: Automated Documentation Synthesis ---")

    # Reset singleton engines to prevent interference from previous tests
    from src.governance.co_consciousness import get_co_consciousness_engine
    from src.governance.omega_interlock import get_omega_interlock

    get_omega_interlock().reset()
    get_co_consciousness_engine().reset()

    orchestrator = AgentOrchestrator(max_workers=1)
    agent_name = "doc_test_agent"
    agent = MockAgent(AgentConfig(name=agent_name, agent_type="mock", goal="Test autonomous documentation synthesis."))
    orchestrator.register_agent(agent_name, agent)

    # 1. Run workflow
    print(f"Running workflow for {agent_name}...")
    result = await orchestrator.run_workflow([agent_name], initial_state={"task": "Generate docs."})

    print(f"Workflow success: {result.success}")
    assert result.success is True

    # 2. Check if documentation file exists
    # We wait a bit because synthesis is an asyncio task
    print("Waiting for documentation synthesis task to complete...")
    await asyncio.sleep(15)

    doc_path = Path(f"docs/agents/{agent_name}.md")
    print(f"Checking for documentation file at: {doc_path}")

    if doc_path.exists():
        print("SUCCESS: Documentation file found!")
        with open(doc_path, encoding="utf-8") as f:
            content = f.read()
            print("\n--- Generated Documentation Snippet ---")
            print(content[:200] + "...")
        assert "# Agent: doc_test_agent" in content
    else:
        print("FAILURE: Documentation file NOT found!")
        raise AssertionError("Documentation file was not generated.")

    # 3. Test manual synthesis (Phase 77/124)
    print("\nTesting swarm manual synthesis...")
    doc_engine = get_doc_synthesis_engine()
    await doc_engine.capture_insight("test_swarm", "initialization", {"status": "ok", "version": "1.0"})

    manual = await doc_engine.synthesize_manual("test_swarm")
    print("\n--- Generated Swarm Manual Snippet ---")
    print(manual[:200] + "...")
    assert "# Swarm Manual: test_swarm" in manual


if __name__ == "__main__":
    asyncio.run(test_phase_124_doc_synthesis())
