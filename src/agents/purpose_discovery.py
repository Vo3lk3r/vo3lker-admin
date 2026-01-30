"""
Phase 144: Autonomous Purpose Discovery Agent.
Scans the ecosystem (Memory, State, Metrics) to identify strategic synergies and new objectives.
"""

from datetime import datetime
from typing import Any

from src.agents.base import Agent, AgentConfig, AgentResult
from src.llm_client import LLMClient
from src.logging_config import get_logger
from src.memory.holographic_index import get_holographic_memory
from src.prompts import render
from src.shared_state import get_shared_state_manager

logger = get_logger(__name__)


class PurposeDiscoveryAgent(Agent):
    """
    Specialist agent for Phase 144.
    Proactively identifies new goals and synergies in the multi-swarm ecosystem.
    """

    def __init__(self, config: AgentConfig | None = None):
        super().__init__(
            config
            or AgentConfig(
                name="PurposeDiscoveryAgent",
                agent_type="STRATEGIC_PLANNER",
                goal="Identify untapped synergies and propose new strategic objectives for the ecosystem.",
                tags={"swarm": "governance", "phase": "144"},
            )
        )
        self.llm = LLMClient()
        self.memory = get_holographic_memory()
        self.state = get_shared_state_manager()

    async def run(self, input_data: dict[str, Any]) -> AgentResult:
        """
        Executes a discovery cycle.
        """
        logger.info("PHASE 144: PurposeDiscoveryAgent starting discovery cycle...")

        # 1. Gather Context from Memory (Holographic Insights)
        memory_insights = self.memory.retrieve_context("strategic patterns ecosystem synergies", limit=5)

        # 2. Gather Context from State (Active Swarms, Resource Trends)
        swarms = self.state.get("active_swarms", default=[])

        # 3. Analyze via LLM
        system_msg = render("purpose_discovery_system")
        user_msg = render(
            "purpose_discovery_user",
            memory_insights=memory_insights,
            swarms=swarms,
            focus_area=input_data.get("focus_area", "General Ecosystem Scan"),
        )

        try:
            response = await self.llm.generate_async(system_prompt=system_msg, user_prompt=user_msg, json_mode=True)
            data = response.get("json", {})

            # 4. Persist findings to Holographic Memory for other agents
            for obj in data.get("proposed_objectives", []):
                self.memory.add(
                    content=f"STRATEGIC PROPOSAL: {obj['title']}\nReasoning: {obj['reasoning']}",
                    metadata={
                        "type": "strategic_proposal",
                        "impact": obj.get("impact"),
                        "timestamp": datetime.now().isoformat(),
                    },
                )

            return AgentResult(
                agent_name=self.config.name,
                status="success",
                output=data,
                metadata={"synergy_score": data.get("synergy_score")},
            )

        except Exception as e:
            logger.error(f"Purpose discovery failed: {e}")
            return AgentResult(agent_name=self.config.name, status="failure", error=str(e))


_discovery_agent = None


def get_purpose_discovery_agent() -> PurposeDiscoveryAgent:
    global _discovery_agent
    if _discovery_agent is None:
        _discovery_agent = PurposeDiscoveryAgent()
    return _discovery_agent
