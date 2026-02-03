import json
import logging
import os
import re
from typing import Any

from src.agents.base import AgentConfig
from src.agents.neural_sync import get_neural_sync_engine
from src.llm_client import LLMClient
from src.prompts import render

logger = logging.getLogger(__name__)


class SubSwarmManager:
    """
    PHASE 132: Autonomous Sub-Swarm Synthesis.
    Dynamically generates specialized sub-swarms for complex tasks.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(SubSwarmManager, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self.llm = LLMClient()
        self.neural_sync = get_neural_sync_engine()
        self.active_sub_swarms: dict[str, dict[str, Any]] = {}
        logger.info("PHASE 132: SubSwarmManager initialized.")

    async def analyze_task_for_swarm(self, task_description: str) -> dict[str, Any]:
        """
        Analyze a task to see if it requires a sub-swarm and what kind of agents.
        PHASE 133: Incorporates neural context from other swarms.
        """
        neural_context = ""
        if hasattr(self, "neural_sync"):
            insight = await self.neural_sync.synthesize_collective_insight(task_description)
            if insight:
                neural_context = f"\nNEURAL INSIGHTS FROM OTHER SWARMS:\n{insight}\n"

        system_prompt = render("sub_swarm_architect_system", NEURAL_CONTEXT=neural_context)

        user_prompt = render("sub_swarm_architect_user", TASK_DESCRIPTION=task_description)

        try:
            # In test mode, we might return a mock response if no LLM is available
            if os.getenv("VO3LK3R_TEST_MODE") == "1" and not os.getenv("OLLAMA_HOST"):
                return {
                    "requires_swarm": True,
                    "swarm_name": "TestSwarm",
                    "agents": [
                        {"name": "test_agent_1", "role": "researcher", "goal": "Find data", "depends_on": []},
                        {
                            "name": "test_agent_2",
                            "role": "writer",
                            "goal": "Write report",
                            "depends_on": ["test_agent_1"],
                        },
                    ],
                    "reasoning": "Test mode simulation.",
                }

            response = await self.llm.generate_async(system_prompt=system_prompt, user_prompt=user_prompt)
            content = response["content"]
            json_match = re.search(r"(\{.*\})", content, re.DOTALL)
            if json_match:
                return json.loads(json_match.group(1))
            return {"requires_swarm": False, "reasoning": "Failed to parse architect response."}
        except Exception as e:
            logger.error(f"PHASE 132: Task analysis failed: {e}")
            return {"requires_swarm": False, "reasoning": str(e)}

    def synthesize_swarm_agents(self, swarm_def: dict[str, Any]) -> list[AgentConfig]:
        """
        Convert LLM swarm definition to AgentConfig objects.
        """
        configs = []
        swarm_name = swarm_def.get("swarm_name", "SubSwarm")
        for agent_def in swarm_def.get("agents", []):
            name = f"{swarm_name}_{agent_def['name']}"
            config = AgentConfig(
                name=name,
                agent_type="specialist",
                goal=agent_def["goal"],
                timeout=300,
                tags={"swarm": swarm_name, "role": agent_def.get("role", "general")},
            )
            configs.append(config)
        return configs


def get_sub_swarm_manager() -> SubSwarmManager:
    return SubSwarmManager()


def reset_sub_swarm_manager_singleton():
    """Reset the global sub swarm manager instance (for testing)."""
    SubSwarmManager._instance = None
