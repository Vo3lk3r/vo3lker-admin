import asyncio

import pytest

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import Agent, AgentConfig, AgentResult


class SkillTestAgent(Agent):
    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.retried = False

    async def run(self, input_data: dict) -> AgentResult:
        if not self.retried:
            self.retried = True
            # Simulate a missing library error
            return AgentResult(
                status="failure",
                output={},
                error="ImportError: No module named 'scikit-learn'",
                agent_name=self.config.name,
            )

        # On retry, simulate success
        return AgentResult(
            status="success",
            output={"message": "Data processed with scikit-learn (simulated)"},
            agent_name=self.config.name,
        )


@pytest.mark.asyncio
async def test_phase_126_automatic_skill_acquisition():
    print("\n--- Testing Phase 126: Automatic Skill Acquisition on ImportError ---")

    import os

    os.environ["VO3LK3R_DISABLE_SPECULATION"] = "1"

    orchestrator = AgentOrchestrator(max_workers=1)
    agent_name = "skill_test_agent"
    agent = SkillTestAgent(AgentConfig(name=agent_name, agent_type="test", goal="Test skill acquisition"))
    orchestrator.register_agent(agent_name, agent)

    # Run workflow
    print(f"Running workflow for {agent_name}...")
    result = await orchestrator.run_workflow([agent_name], initial_state={"task": "ML task"})

    print(f"Workflow success: {result.success}")
    assert result.success is True

    # Check if skill was registered
    skills = orchestrator.skill_engine.get_available_skills()
    print(f"Available skills: {[s['library'] for s in skills]}")
    assert any(s["library"] == "scikit-learn" for s in skills)

    print("SUCCESS: Automatic skill acquisition and retry verified!")


if __name__ == "__main__":
    asyncio.run(test_phase_126_automatic_skill_acquisition())
