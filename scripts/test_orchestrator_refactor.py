import asyncio
import logging
import os
import sys

# Add project root to sys.path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(project_root)

from src.agent_orchestrator import AgentOrchestrator


async def test_orchestrator_refactor():
    logging.basicConfig(level=logging.INFO)
    print("--- Validating AgentOrchestrator Refactor ---")

    # Initialize orchestrator
    orchestrator = AgentOrchestrator()

    # Define a simple workflow (ensure agents exist in AGENTS.md/config)
    # We'll use agents that are likely to have mock implementations or are safe to call
    workflow = ["GeneralistAgent"]

    print(f"Running workflow: {workflow}")
    result = await orchestrator.run_workflow(
        workflow=workflow,
        initial_state={"goal": "Test the refactored orchestrator"},
    )

    print("\nWorkflow Results:")
    print(f"Success: {result.success}")
    print(f"Execution Order: {result.execution_order}")
    print(f"Duration: {result.total_duration_seconds:.2f}s")

    if result.error:
        print(f"Error: {result.error}")

    for agent, res in result.agent_results.items():
        print(f"Agent: {agent}, Status: {res.status}, Duration: {res.duration_seconds:.2f}s")


if __name__ == "__main__":
    asyncio.run(test_orchestrator_refactor())
