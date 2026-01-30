import asyncio
import os

import pytest

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import Agent, AgentConfig, AgentResult


class CapabilityRequestAgent(Agent):
    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.retried = False

    async def run(self, input_data: dict) -> AgentResult:
        if not self.retried:
            self.retried = True
            return AgentResult(
                status="failure",
                output={},
                error="MISSING_TOOL: create a file named phase114_test_v2.txt with content 'VO3LK3R_V2'",
                agent_name=self.config.name,
            )

        # In a real scenario, the tool would be used here.
        # For the test, we just check if we reached the retry.
        # We can check if the tool file was actually created by the manager.
        return AgentResult(status="success", output={"msg": "Retried successfully"}, agent_name=self.config.name)


@pytest.mark.asyncio
async def test_phase_114_autonomous_synthesis_retry():
    os.environ["VO3LK3R_DISABLE_SPECULATION"] = "1"
    orchestrator = AgentOrchestrator()
    config = AgentConfig(name="tool_requester", goal="test synthesis of a unique tool", agent_type="test")
    agent = CapabilityRequestAgent(config)

    orchestrator.register_agent("tool_requester", agent)

    # Initial run - tool doesn't exist, should trigger synthesis
    # Requirement is: create a file named phase114_test_v2.txt with content 'VO3LK3R_V2'
    result = await orchestrator.run_workflow(initial_state={}, workflow=["tool_requester"])

    try:
        assert result.success is True
        assert result.agent_results["tool_requester"].status == "success"

        # Check if a tool was actually created in src/tools/autonomous
        tool_dir = "src/tools/autonomous"
        assert os.path.exists(tool_dir)
        files = os.listdir(tool_dir)
        assert any(f.startswith("autotool_") for f in files)

        print("✅ Phase 114: Autonomous Tool Synthesis & Retry verified.")
    finally:
        await orchestrator.close()


if __name__ == "__main__":
    asyncio.run(test_phase_114_autonomous_synthesis_retry())
