import asyncio
import os
import sys
import time

# Add current directory to path
sys.path.append(os.getcwd())

from src.agent_orchestrator import AgentOrchestrator
from src.agents.autonomous_tool_manager import get_autonomous_tool_manager
from src.agents.base import Agent, AgentConfig, AgentResult


class ResearchAgent(Agent):
    """An agent that requires a specific tool to complete its task."""

    async def _execute(self, input_data: dict) -> dict:
        self.logger.info("ResearchAgent executing...")

        # Check if we have the required tool
        tool_manager = get_autonomous_tool_manager()
        # Look for a tool that satisfies our requirement
        has_weather_tool = any("weather" in name.lower() or "AutoTool" in name for name in tool_manager.active_tools)

        if not has_weather_tool:
            self.logger.warning("ResearchAgent: Missing weather tool! Failing with MISSING_TOOL error.")
            # This specific error string triggers the orchestrator's Phase 114 logic
            return {"status": "failure", "error": "MISSING_TOOL: weather_api_lookup"}

        self.logger.info("ResearchAgent: Weather tool found! Completing task.")
        return {"status": "success", "output": {"weather": "Sunny, 25°C", "location": "Berlin"}}

    async def run(self, input_data: dict) -> AgentResult:
        # Override run to handle the AgentResult wrapper for this demo
        start_time = time.time()
        try:
            res = await self._execute(input_data)
            return AgentResult(
                agent_name=self.config.name,
                status=res.get("status", "success"),
                output=res.get("output", {}),
                error=res.get("error"),
                duration_seconds=time.time() - start_time,
            )
        except Exception as e:
            return AgentResult(
                agent_name=self.config.name, status="failure", error=str(e), duration_seconds=time.time() - start_time
            )


async def demo_tool_synthesis():
    print("--- Phase 114: Autonomous Tool Synthesis Demo ---")

    # Disable speculation to ensure the tool synthesis logic is triggered
    os.environ["VO3LK3R_DISABLE_SPECULATION"] = "1"

    orchestrator = AgentOrchestrator()

    research_agent = ResearchAgent(
        AgentConfig(name="researcher", goal="Find weather data for Berlin", agent_type="researcher")
    )

    orchestrator.register_agent("researcher", research_agent)

    print("Starting workflow that will trigger tool synthesis...")
    result = await orchestrator.run_workflow(["researcher"])

    print("\n--- Workflow Results ---")
    print(f"Success: {result.success}")
    if result.agent_results.get("researcher"):
        res = result.agent_results["researcher"]
        print(f"Researcher Status: {res.status}")
        print(f"Researcher Output: {res.output}")
        if res.error:
            print(f"Researcher Error: {res.error}")

    await orchestrator.stop()


if __name__ == "__main__":
    asyncio.run(demo_tool_synthesis())
