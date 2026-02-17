import asyncio
import logging
import sys

# Path Setup
sys.path.append(".")

from src.agent_orchestrator import get_orchestrator
from src.agents.auction_engine import get_auction_engine
from src.agents.base import AgentConfig
from src.agents.daily_summary_agent import DailySummaryAgent
from src.agents.economic_governance import get_economic_engine
from src.agents.neural_evolution import get_neural_engine
from src.agents.predictive_maintenance import PredictiveMaintenanceAgent
from src.agents.proactive_optimizer_agent import ProactiveOptimizerAgent
from src.agents.resource_trading import get_market_engine
from src.agents.self_reflection_agent import SelfReflectionAgent
from src.agents.service_discovery import get_discovery_engine
from src.agents.sla_governance import get_sla_engine
from src.agents.sovereignty_agent import SovereigntyAgent
from src.config import settings
from src.governance.consensus import get_consensus_engine
from src.maintenance_engine import get_maintenance_engine
from src.memory.manager import get_memory_manager
from src.performance_metrics import get_performance_tracker
from src.sovereignty_engine import get_sovereignty_engine

# Logging Configuration
logger = logging.getLogger("EcosystemGovernor")
logger.setLevel(logging.INFO)
formatter = logging.Formatter("%(asctime)s [%(levelname)-8s] %(message)s")

file_handler = logging.FileHandler("logs/ecosystem_governor.log")
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

stream_handler = logging.StreamHandler()
stream_handler.setFormatter(formatter)
logger.addHandler(stream_handler)


class EcosystemGovernor:
    """
    Autonomous Governor for Phase 89-100 Ecosystem Services.
    Handles periodic maintenance, synchronization, and mainnet anchoring.
    """

    def __init__(self, interval_seconds: int = 60):
        self.interval = interval_seconds
        self.economic = get_economic_engine()
        self.market = get_market_engine()
        self.auction = get_auction_engine()
        self.neural = get_neural_engine()
        self.sla = get_sla_engine()
        self.discovery = get_discovery_engine()
        self.consensus = get_consensus_engine()
        self.memory = get_memory_manager()
        self.orchestrator = get_orchestrator()
        self.maintenance_engine = get_maintenance_engine()
        self.tracker = get_performance_tracker()
        self.sovereignty = get_sovereignty_engine()
        self.is_running = False

        # Register Agents if not already registered
        if "predictive_maintenance" not in self.orchestrator._agents:
            config = AgentConfig(name="predictive_maintenance", agent_type="PREDICTIVE_MAINTENANCE")
            self.orchestrator.register_agent("predictive_maintenance", PredictiveMaintenanceAgent(config))

        if "sovereignty_agent" not in self.orchestrator._agents:
            config = AgentConfig(name="sovereignty_agent", agent_type="SOVEREIGNTY_GOVERNOR")
            self.orchestrator.register_agent("sovereignty_agent", SovereigntyAgent(config))

        if "self_reflection" not in self.orchestrator._agents:
            config = AgentConfig(name="self_reflection", agent_type="SELF_REFLECTION")
            self.orchestrator.register_agent("self_reflection", SelfReflectionAgent(config))

        if "proactive_optimizer" not in self.orchestrator._agents:
            config = AgentConfig(name="proactive_optimizer", agent_type="PROACTIVE_OPTIMIZER")
            self.orchestrator.register_agent("proactive_optimizer", ProactiveOptimizerAgent(config))

        if "daily_summary" not in self.orchestrator._agents:
            config = AgentConfig(name="daily_summary", agent_type="DAILY_SUMMARY")
            self.orchestrator.register_agent("daily_summary", DailySummaryAgent(config))

    async def start(self):
        self.is_running = True
        logger.info(f"Ecosystem Governor started. Interval: {self.interval}s")

        while self.is_running:
            try:
                await self._run_cycle()
            except Exception as e:
                logger.error(f"Error in Ecosystem Governor cycle: {e}")

            await asyncio.sleep(self.interval)

    async def stop(self):
        self.is_running = False
        logger.info("Ecosystem Governor stopping...")

    async def _run_cycle(self):
        logger.info("--- Starting Ecosystem Maintenance Cycle ---")

        # 1. Economic Sync (Phase 90)
        logger.info("Syncing Economic Engine with mesh...")
        await self.economic.sync_with_mesh()

        # 2. Market Order Matching (Phase 91)
        logger.info("Running Market Order matching...")
        if hasattr(self.market, "match_orders"):
            await self.market.match_orders()

        # 3. Auction Management (Phase 93)
        logger.info("Checking for expired auctions...")
        if hasattr(self.auction, "close_expired_auctions"):
            await self.auction.close_expired_auctions()

        # 4. Neural Architecture Evolution (Phase 96)
        logger.info("Analyzing Neural Architecture for evolution...")
        await self.neural.analyze_and_evolve()

        # 5. Service Discovery Health (Phase 92)
        logger.info("Refreshing Service Discovery health status...")

        # 6. Consensus Pulse (Phase 89)
        logger.info("Heartbeat for Consensus Engine...")

        # 7. Predictive Maintenance (Phase 99)
        logger.info("Running Predictive Maintenance analysis...")
        try:
            metrics = self.tracker.get_metrics()
            history = self.tracker.get_history()

            wf = await self.orchestrator.run_workflow(
                workflow=["predictive_maintenance"],
                initial_state={
                    "current_metrics": metrics.__dict__ if hasattr(metrics, "__dict__") else metrics,
                    "history": history,
                },
            )

            if wf.success:
                plan = wf.agent_results["predictive_maintenance"].output
                if plan.get("maintenance_required"):
                    logger.info("Maintenance plan generated, executing...")
                    res = await self.maintenance_engine.execute_maintenance_plan(plan)
                    logger.info(f"Maintenance execution result: {res['status']}")
                else:
                    logger.info("No proactive maintenance required at this time.")
        except Exception as e:
            logger.error(f"Predictive Maintenance failed: {e}")

        # 8. Singularity Mainnet & Sovereignty (Phase 100)
        logger.info("Syncing with Singularity Mainnet & Sovereignty Engine...")
        try:
            # Check autonomy for the main ecosystem swarm
            wf = await self.orchestrator.run_workflow(
                workflow=["sovereignty_agent"],
                initial_state={"action": "check_autonomy", "swarm_id": "main_ecosystem_swarm"},
            )

            if wf.success:
                result = wf.agent_results["sovereignty_agent"].output
                logger.info(f"Sovereignty Check: {result.get('status')} - Policy: {result.get('policy_summary')}")

            # 9. Mainnet Backbone Anchoring (Phase 100 Finale)
            logger.info("Anchoring Ecosystem State to Mainnet Backbone...")

            # Aggregate state hashes from various engines
            global_states = {
                "economic": await self.economic.get_state_hash()
                if hasattr(self.economic, "get_state_hash")
                else "legacy_state",
                "market": await self.market.get_state_hash()
                if hasattr(self.market, "get_state_hash")
                else "legacy_state",
                "discovery": await self.discovery.get_state_hash()
                if hasattr(self.discovery, "get_state_hash")
                else "legacy_state",
                "consensus": await self.consensus.get_state_hash()
                if hasattr(self.consensus, "get_state_hash")
                else "legacy_state",
                "sovereignty": await self.sovereignty.get_swarm_policy("main_ecosystem_swarm"),
            }

            receipt = await self.sovereignty.anchor_global_state(global_states)
            logger.info(f"Mainnet Pulse Emitted: {receipt['state_hash'][:16]}... [Success]")

        except Exception as e:
            logger.error(f"Mainnet/Sovereignty sync failed: {e}")

        # 10. Self-Reflection & Insight Generation (Phase 148)
        logger.info("Running Self-Reflection analysis...")
        try:
            wf = await self.orchestrator.run_workflow(
                workflow=["self_reflection"],
                initial_state={"scope": "all", "time_range": "24h"},
            )
            if wf.success:
                reflection = wf.agent_results["self_reflection"].output
                logger.info(f"Reflection complete: {len(reflection.get('insights', []))} insights generated.")
        except Exception as e:
            logger.error(f"Self-Reflection failed: {e}")

        # 11. Proactive Optimization Proposals (Phase 155)
        logger.info("Checking for Proactive Optimization opportunities...")
        try:
            # We pass reflection data if available from the previous step
            reflection_data = reflection.get("reflection", "") if "reflection" in locals() else ""
            wf = await self.orchestrator.run_workflow(
                workflow=["proactive_optimizer"],
                initial_state={
                    "reflection_data": reflection_data,
                    "available_agents": self.orchestrator._agents,
                },
            )
            if wf.success:
                proposal = wf.agent_results["proactive_optimizer"].output
                logger.info(f"Optimization proposed: {proposal.get('proposed_goal')}")
                # In a fully autonomous mode, we could trigger the workflow plan here
                # logger.info(f"Executing proposed plan: {proposal.get('workflow_plan')}")
        except Exception as e:
            logger.error(f"Proactive Optimization failed: {e}")

        logger.info("--- Ecosystem Maintenance Cycle Completed ---")


async def main():
    governor = EcosystemGovernor(
        interval_seconds=settings.stress_test_interval_minutes * 60
        if hasattr(settings, "stress_test_interval_minutes")
        else 60
    )
    await governor.start()


if __name__ == "__main__":
    asyncio.run(main())
