"""
PHASE 155: Proactive Optimizer Agent.
Analyzes patterns from SelfReflectionAgent and activity from UserObserver
to proactively propose executable workflows.
"""

import logging
from typing import Any

from src.agents.base import Agent, AgentConfig
from src.agents.goal_decomposition import GoalDecompositionAgent
from src.governance.black_box import get_black_box
from src.llm_client import LLMClient
from src.prompts import render

logger = logging.getLogger(__name__)


class ProactiveOptimizerAgent(Agent):
    """
    Agent that proactively identifies optimization opportunities and generates workflow plans.
    """

    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.llm = LLMClient()
        self.black_box = get_black_box()
        # Internal decomposer for generating plans
        self.decomposer = GoalDecompositionAgent(AgentConfig(name="internal_decomposer", agent_type="GOAL_ARCHITECT"))

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """
        Analyzes context and proposes a proactive workflow plan.
        """
        reflection_data = input_data.get("reflection_data", "Keine Reflexionsdaten verfügbar.")
        available_agents = input_data.get("available_agents", {})
        recent_activities = self._get_recent_activities()

        # Get capabilities for better goal identification
        agent_capabilities = {}
        for name, agent in available_agents.items():
            if hasattr(agent, "get_capabilities"):
                agent_capabilities[name] = agent.get_capabilities()
            elif hasattr(agent, "config") and hasattr(agent.config, "goal"):
                agent_capabilities[name] = [agent.config.goal]

        # 1. Identify a proactive optimization goal
        import json

        prompt = render(
            "proactive_optimizer_user",
            reflection_data=reflection_data,
            recent_activities=recent_activities,
            agent_capabilities=json.dumps(agent_capabilities, indent=2),
        )

        try:
            goal_raw = await self.llm.generate_async(
                system_prompt=render("proactive_optimizer_system"), user_prompt=prompt, max_tokens=200
            )
            goal = goal_raw if isinstance(goal_raw, str) else goal_raw.get("content", "Kein Ziel identifiziert.")

            # 2. Decompose goal into a workflow
            decomposition_result = await self.decomposer._execute({"goal": goal, "available_agents": available_agents})

            return {
                "status": "success",
                "proposed_goal": goal,
                "workflow_plan": decomposition_result.get("plan", {}),
                "rationale": "Vorgeschlagen basierend auf Verhaltensmustern und System-Historie.",
            }

        except Exception as e:
            logger.error(f"PHASE 155: Proactive optimization failed: {e}")
            raise

    def _get_recent_activities(self) -> str:
        events = self.black_box.get_chain()
        # Track multiple event types for better context
        relevant_types = ["user_activity", "user_thought", "user_decision", "user_command"]
        relevant = [e for e in events if e.get("event_type") in relevant_types]

        if not relevant:
            return "Keine Aktivitäten aufgezeichnet."

        lines = []
        for e in relevant[-15:]:  # Last 15 events
            etype = e.get("event_type", "unknown")
            details = e.get("details", {})

            if etype == "user_thought":
                lines.append(f"- GEDANKE: {details.get('thought', '')}")
            elif etype == "user_decision":
                lines.append(f"- ENTSCHEIDUNG: {details.get('decision', '')} (Grund: {details.get('rationale', '')})")
            elif etype == "user_command":
                lines.append(f"- BEFEHL: {details.get('command', '')} (Zweck: {details.get('purpose', '')})")
            else:
                lines.append(f"- AKTIVITÄT: {details.get('activity_type', 'unbekannt')}")

        return "\n".join(lines)
