import asyncio
import os
import sys

# Add project root to path
sys.path.append(os.getcwd())

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import Agent, AgentConfig, AgentResult


class MockImportErrorAgent(Agent):
    def __init__(self, config):
        super().__init__(config)
        self.fail_count = 0

    async def run(self, input_data: dict) -> AgentResult:
        if self.fail_count == 0:
            self.fail_count += 1
            return AgentResult(
                agent_name=self.config.name,
                status="failure",
                output={},
                duration_seconds=0.1,
                error="ModuleNotFoundError: No module named 'pandas'",
            )
        else:
            return AgentResult(
                agent_name=self.config.name,
                status="success",
                output={"result": "Data processed successfully with pandas."},
                duration_seconds=0.5,
            )


async def test_phase_126():
    print("\n" + "=" * 50)
    print("VALIDATING PHASE 126: DYNAMIC SKILL ACQUISITION")
    print("=" * 50)

    orchestrator = AgentOrchestrator()

    # Register an agent that fails with ImportError initially
    agent = MockImportErrorAgent(AgentConfig(name="data_agent", goal="Analyze data", agent_type="data"))
    orchestrator.register_agent("data_agent", agent)

    print("\n[1] Testing Skill Acquisition on ImportError...")

    # Run agent logic
    result = await orchestrator._execute_agent_logic(
        "data_agent", orchestrator._agents["data_agent"], {"data": "some data"}
    )

    if result.status == "success" and "pandas" in str(result.output):
        print("✅ SUCCESS: Missing library 'pandas' detected, skill acquired, and agent retried successfully.")

        # Verify it's in the registry
        skills = orchestrator.skill_engine.get_available_skills()
        if any(s["library"] == "pandas" for s in skills):
            print("✅ SUCCESS: 'pandas' skill found in SkillRegistry.")
        else:
            print("❌ FAILURE: 'pandas' skill NOT found in SkillRegistry.")
    else:
        print(f"❌ FAILURE: Skill acquisition or retry failed. Result: {result.status}, Error: {result.error}")

    print("\n" + "=" * 50)
    print("PHASE 126 VALIDATION COMPLETE")
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(test_phase_126())
