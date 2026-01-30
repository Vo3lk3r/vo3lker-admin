import asyncio
import logging

import pytest

from src.agent_orchestrator import AgentOrchestrator
from src.memory.holographic_index import get_holographic_memory

logging.basicConfig(level=logging.INFO)


@pytest.mark.asyncio
async def test_purpose_discovery():
    print("\n--- PHASE 144: Purpose Discovery Test ---")

    orchestrator = AgentOrchestrator()
    memory = get_holographic_memory()
    memory.clear()

    # 1. Inject some patterns into memory
    memory.add("Swarm A is struggling with high token usage in legal tasks.", {"topic": "bottleneck"})
    memory.add("Swarm B has optimized local LLM routing for German text.", {"topic": "optimization"})
    memory.add("There is no shared cache between Swarm A and Swarm B for legal embeddings.", {"topic": "synergy_gap"})

    await memory.synthesize_holographic_nodes("bottlenecks and synergies")

    # 2. Run Purpose Discovery
    print("Running Purpose Discovery Agent...")
    result = await orchestrator.run_workflow(
        workflow=["purpose_discovery"], initial_state={"focus_area": "Multi-swarm efficiency"}
    )

    print(f"\nWorkflow Success: {result.success}")
    if result.success:
        discovery_output = result.agent_results["purpose_discovery"].output
        print(f"Synergy Score: {discovery_output.get('synergy_score')}")
        print("\nProposed Objectives:")
        for obj in discovery_output.get("proposed_objectives", []):
            print(f"- {obj['title']}: {obj['reasoning']}")

        # 3. Verify that a strategic proposal was added to memory
        proposals = memory.search("STRATEGIC PROPOSAL")
        print(f"\nStrategic Proposals in Memory: {len(proposals)}")


if __name__ == "__main__":
    asyncio.run(test_purpose_discovery())
