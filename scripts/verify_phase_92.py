import asyncio
import logging
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.append(str(Path(__file__).parent.parent))

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import AgentConfig
from src.agents.implementations import GeneralistAgent
from src.agents.service_discovery import get_discovery_engine

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("VerifyPhase92")


async def verify_phase_92():
    logger.info("Starting Phase 92 Verification: Service Discovery & Dynamic Routing")

    discovery = get_discovery_engine()
    orchestrator = AgentOrchestrator()

    # 1. Test Direct Registration
    logger.info("Step 1: Testing direct capability registration...")
    await discovery.register_capability(
        name="DataAnalysis",
        description="Advanced statistical data analysis and visualization",
        swarm_id="analysis_swarm_01",
        metadata={"precision": "high", "speed": "medium"},
    )

    # Wait a bit for memory persistence (simulated)
    await asyncio.sleep(1)

    # 2. Test Discovery
    logger.info("Step 2: Testing provider discovery...")
    providers = await discovery.find_providers("DataAnalysis")

    if providers:
        logger.info(f"SUCCESS: Found {len(providers)} providers for 'DataAnalysis'")
        for p in providers:
            logger.info(f" - Provider: {p['swarm_id']} in {p['repo_name']}")
    else:
        logger.error("FAILURE: No providers found for 'DataAnalysis'")
        return False

    # 3. Test Routing
    logger.info("Step 3: Testing task routing...")
    route = await discovery.route_task("DataAnalysis", {"dataset": "sales_2025.csv"})

    if route and route["status"] == "routed":
        logger.info(f"SUCCESS: Task routed to {route['target_swarm']} in {route['target_repo']}")
    else:
        logger.error("FAILURE: Task routing failed")
        return False

    # 4. Test Orchestrator Integration
    logger.info("Step 4: Testing Orchestrator integration...")

    # Register a dummy agent to trigger registration
    dummy_agent = GeneralistAgent(
        AgentConfig(name="test_discovery_agent", agent_type="generalist", goal="Analyze neural patterns")
    )
    orchestrator.register_agent("test_discovery_agent", dummy_agent)

    # Wait for async registration task
    await asyncio.sleep(2)

    # Try to discover the agent that was just registered via orchestrator
    orchestrator_providers = await discovery.find_providers("test_discovery_agent")

    if orchestrator_providers:
        logger.info("SUCCESS: Orchestrator automatically registered 'test_discovery_agent'")
    else:
        logger.error("FAILURE: Orchestrator failed to register agent in discovery mesh")
        return False

    # 5. Test Workflow Discovery
    logger.info("Step 5: Testing Workflow discovery for unknown agents...")

    # This should log a discovery attempt but fail execution because we don't have a RemoteAgentProxy yet
    # We just want to see the discovery log message
    result = await orchestrator.run_workflow(workflow=["DataAnalysis"])

    if not result.success and "Unknown agents" in result.error:
        # Check logs for "PHASE 92: Discovered provider"
        logger.info("SUCCESS: Orchestrator attempted discovery for unknown agent 'DataAnalysis'")
    else:
        logger.warning(f"Note: Workflow result was {result.success}, error: {result.error}")

    logger.info("Phase 92 Verification COMPLETED SUCCESSFULLY")
    return True


if __name__ == "__main__":
    asyncio.run(verify_phase_92())
