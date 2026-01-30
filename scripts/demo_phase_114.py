import asyncio
import os
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.append(str(Path(__file__).parent.parent))

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import AgentConfig
from src.agents.implementations import GeneralistAgent


async def run_demo():
    print("=== Phase 114: Self-Synthesizing Tools Demo ===")

    # Ensure we use test mode to avoid real API costs, but we want to see the process
    os.environ["VO3LK3R_TEST_MODE"] = "1"

    orchestrator = AgentOrchestrator()

    # 1. Register a generalist agent
    config = AgentConfig(name="demo_agent", agent_type="generalist", goal="Demonstrate tool synthesis")
    agent = GeneralistAgent(config)
    orchestrator.register_agent("demo_agent", agent)

    print("\n[1] Agent requesting a non-existent capability: 'calculate_quantum_hash'...")

    # We manually trigger the capability request that would normally happen inside an agent's _execute
    # but for demo purposes we call the tool manager directly
    tool_manager = orchestrator.tool_manager

    requirement = "A tool that calculates a simulated quantum hash of a string. It should return a hex string."
    result = await tool_manager.request_capability("demo_agent", requirement)

    if result["success"]:
        tool_name = result["tool_name"]
        print(f"SUCCESS: Synthesized tool '{tool_name}'")

        # 2. Run the newly synthesized tool
        print(f"\n[2] Running the new tool '{tool_name}'...")
        # Most synthesized tools take arbitrary kwargs or a specific 'data' field
        # We try a few variants or just pass a simple string if it's a quantum hash
        try:
            tool_result = await tool_manager.run_tool(tool_name, data="Hello World")
        except Exception:
            tool_result = await tool_manager.run_tool(tool_name, text="Hello World")

        print(f"Tool Output: {tool_result}")
    else:
        print(f"FAILED: {result.get('error')}")

    await orchestrator.stop()
    print("\n=== Demo Completed ===")


if __name__ == "__main__":
    asyncio.run(run_demo())
