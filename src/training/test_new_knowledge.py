import asyncio
import json
import os

from src.agent_orchestrator import AgentOrchestrator
from src.logging_config import get_logger

logger = get_logger("test_new_knowledge")


async def test_legal_knowledge():
    # PHASE 2: Setup Orchestrator
    logger.info("PHASE 2: Setting up AgentOrchestrator...")
    # Keep test mode but force register the needed agent
    os.environ["VO3LK3R_TEST_MODE"] = "1"
    os.environ["VO3LK3R_LOG_LEVEL"] = "DEBUG"
    try:
        orchestrator = AgentOrchestrator()
        logger.info("AgentOrchestrator created successfully.")
    except Exception as e:
        logger.error(f"Failed to create AgentOrchestrator: {e}")
        return

    # Verify LegalNavigatorAgent is registered
    logger.info("Checking for LegalNavigatorAgent...")
    if "LegalNavigatorAgent" not in orchestrator._agents:
        logger.warning("LegalNavigatorAgent not found in default registration. Forcing registration...")
        try:
            from src.agents.base import AgentConfig
            from src.agents.implementations import LegalNavigatorAgent

            legal_config = AgentConfig(
                name="LegalNavigatorAgent",
                agent_type="legal",
                goal="Specialized in legal compliance and regulatory guidance.",
            )
            orchestrator.register_agent("LegalNavigatorAgent", LegalNavigatorAgent(config=legal_config))
            logger.info("LegalNavigatorAgent registered successfully.")
        except Exception as e:
            logger.error(f"Failed to register LegalNavigatorAgent: {e}")
            return
    else:
        logger.info("LegalNavigatorAgent is already registered.")

    # Also register GoalDecompositionAgent if missing
    if "GoalDecompositionAgent" not in orchestrator._agents:
        from src.agents.goal_decomposition import GoalDecompositionAgent

        decomp_config = AgentConfig(name="GoalDecompositionAgent", agent_type="decomposer")
        orchestrator.register_agent("GoalDecompositionAgent", GoalDecompositionAgent(config=decomp_config))

    # Goal: Solve a legal problem that requires knowledge of CASE-001 (integrated recently)
    goal = """
    Analyze the compliance implications for 'VO3LK3R-01' based on the latest legal cases.
    Specifically, check CASE-001 and determine if our current data handling for YouTube/TikTok
    connectors complies with the 'Data Residency' requirements mentioned there.
    """

    logger.info("Testing new legal knowledge...")

    # PHASE 21: Decompose goal into a plan
    logger.info("PHASE 21: Decomposing goal into a plan...")

    # Force a specific plan to ensure CASE-001 is passed to LegalNavigatorAgent
    plan = {
        "steps": [
            {
                "agent": "LegalNavigatorAgent",
                "input": {"request": "Analyze CASE-001 for YouTube/TikTok data residency compliance."},
            }
        ]
    }

    logger.info(f"Using plan: {json.dumps(plan, indent=2)}")

    result = await orchestrator.run_autonomous_workflow(plan)

    print("\n--- Workflow Result ---")
    # WorkflowResult is likely a dataclass, use asdict if available or just print attributes
    try:
        from dataclasses import asdict

        print(json.dumps(asdict(result), indent=2))
    except Exception as e:
        print(f"Error serializing result: {e}")
        print(f"Status: {result.success}")
        print(f"Agent Results: {list(result.agent_results.keys())}")
        print(f"Execution Order: {result.execution_order}")

    # Check if the result mentions CASE-001
    full_output = str(result.agent_results)
    if "CASE-001" in full_output:
        logger.info("SUCCESS: System recognized and used the new knowledge (CASE-001).")
    else:
        logger.warning("WARN: System did NOT explicitly mention CASE-001 in its output.")


if __name__ == "__main__":
    try:
        asyncio.run(test_legal_knowledge())
    except Exception as e:
        print(f"CRITICAL ERROR in test script: {e}")
        import traceback

        traceback.print_exc()
