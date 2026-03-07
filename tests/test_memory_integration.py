import asyncio

import pytest

pytest.importorskip("chromadb", reason="chromadb not installed; skipping memory integration tests")

from src.agents.base import Agent, AgentConfig
from src.memory.vector_store import VectorMemory


# Mock Agent Implementation
class MemoryTestAgent(Agent):
    async def _execute(self, input_data: dict) -> dict:
        return {
            "action": "test_action",
            "assessment": "test_assessment",
            "received_context": input_data.get("memory_context", []),
        }


@pytest.mark.asyncio
async def test_agent_memory_integration():
    """Test that agent uses memory to store and retrieve information."""

    # 1. Setup Memory (Ephemeral)
    memory = VectorMemory(use_ephemeral=True)

    # 2. Setup Agent
    config = AgentConfig(name="memory_tester", agent_type="test")
    agent = MemoryTestAgent(config, memory=memory)

    # 3. First Run - Store something
    # The agent base class logic stores the result after execution if "request" is present
    input1 = {"request": "Remember that the sky is blue."}
    result1 = await agent.run(input1)

    assert result1.status == "success"

    # Verify it was stored
    # We can search directly in memory to verify
    stored_items = memory.search("sky is blue", limit=5)
    assert len(stored_items) > 0
    assert "Remember that the sky is blue" in stored_items[0].content

    # 4. Second Run - Retrieve context
    # Now ask something related. The base class should inject context.
    input2 = {"request": "What color is the sky?"}
    result2 = await agent.run(input2)

    # Check if the agent received the context
    context = result2.output.get("received_context", [])
    # The context string format is "[Memory SCORE]: CONTENT"
    assert any("Remember that the sky is blue" in s for s in context)


if __name__ == "__main__":
    # Allow running this file directly
    asyncio.run(test_agent_memory_integration())
