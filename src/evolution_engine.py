import asyncio
import json
from datetime import datetime
from typing import Any

import structlog

from src.governance.efficiency import get_efficiency_monitor
from src.llm_client import LLMClient
from src.prompts import render
from src.shared_state import get_shared_state_manager

logger = structlog.get_logger(__name__)


class RecursiveEvolutionEngine:
    """
    PHASE 111: Recursive Meta-Evolution.
    Autonomously optimizes agent prompts based on historical performance and efficiency metrics.
    """

    def __init__(self):
        self.llm = LLMClient(tuning_mode="precise")
        self.state = get_shared_state_manager()
        self.efficiency = get_efficiency_monitor()
        self.optimization_history = []

    async def optimize_agent_prompt(self, agent_name: str, current_prompt: str) -> dict[str, Any]:
        """Analyzes performance data and suggests an optimized prompt."""

        # 1. Gather Performance Data
        efficiency_stats = self.efficiency.get_aggregate_stats()
        if not isinstance(efficiency_stats, dict):
            efficiency_stats = {"status": "unavailable"}
        # In a real run, we'd fetch specific failures for this agent from the Black Box

        logger.info(f"PHASE 111: Starting recursive optimization for agent '{agent_name}'")

        system_prompt = render("meta_evolution_system")

        user_prompt = render(
            "meta_evolution_user",
            agent_name=agent_name,
            current_prompt=current_prompt,
            efficiency_stats=json.dumps(efficiency_stats),
        )

        response = await self.llm.generate_async(system_prompt=system_prompt, user_prompt=user_prompt, max_tokens=1000)

        try:
            # Clean JSON response
            import re

            text = response.get("content", "") if isinstance(response, dict) else response
            text = str(text or "")
            json_match = re.search(r"\{.*\}", text, re.DOTALL)
            if json_match:
                optimization = json.loads(json_match.group(0))
            else:
                optimization = {"optimized_prompt": current_prompt, "error": "Invalid LLM response format"}
            if not isinstance(optimization, dict):
                optimization = {"optimized_prompt": current_prompt, "error": "Non-dict optimization payload"}

            # 2. Store optimization in Shared State
            try:
                await self.state.set(
                    f"evolution:prompt:{agent_name}",
                    {
                        "original": current_prompt,
                        "optimized": optimization.get("optimized_prompt"),
                        "changes": optimization.get("changes_made", []),
                        "timestamp": datetime.now().isoformat(),
                    },
                    agent_name="evolution_engine",
                )
            except Exception as state_error:
                logger.warning(f"PHASE 111: Failed to persist optimization state: {state_error}")

            logger.info(f"PHASE 111: Prompt for '{agent_name}' optimized. Changes: {optimization.get('changes_made')}")

            return optimization

        except Exception as e:
            logger.error(f"PHASE 111: Error during prompt optimization for '{agent_name}': {e}")
            return {"success": False, "error": str(e)}

    async def run_evolution_cycle(self):
        """Runs a full evolution cycle over all registered agent types."""
        # For demo, we optimize a few core agent types
        core_agents = ["DevOpsEngineerAgent", "LegalNavigatorAgent", "FinanceControllerAgent"]

        tasks = []
        for agent_type in core_agents:
            # Mock current prompt for demonstration
            current_prompt = f"You are a {agent_type} responsible for system tasks."
            tasks.append(self.optimize_agent_prompt(agent_type, current_prompt))

        results = await asyncio.gather(*tasks, return_exceptions=True)
        normalized = []
        for item in results:
            if isinstance(item, Exception):
                normalized.append({"success": False, "error": str(item)})
            else:
                normalized.append(item)
        return normalized


_evolution_engine = None


def get_evolution_engine():
    global _evolution_engine
    if _evolution_engine is None:
        _evolution_engine = RecursiveEvolutionEngine()
    return _evolution_engine
