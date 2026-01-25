"""
Goal Decomposition Agent - Phase 21.
Decomposes high-level goals into executable agent workflows.
"""

import json
from typing import Any

from src.agents.base import Agent
from src.llm_client import LLMClient
from src.prompts import render


class GoalDecompositionAgent(Agent):
    """
    Agent responsible for autonomous goal decomposition and workflow generation.

    Logic:
    1. Analyze high-level goal.
    2. Map goal steps to required capabilities.
    3. Discover agents matching those capabilities.
    4. Generate a dependency graph (DAG).
    5. Formulate the execution plan.
    """

    DEFAULT_CAPABILITIES = ["goal_decomposition", "workflow_generation", "task_planning"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.llm = LLMClient()

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        self.logger.info("GoalDecompositionAgent decomposing goal")

        goal = input_data.get("goal", "")
        available_agents = input_data.get("available_agents", {})

        if not goal:
            return {"status": "failure", "error": "No goal provided"}

        # 1. Prepare agent capability map for the LLM
        agent_capabilities = {}
        for name, agent in available_agents.items():
            if hasattr(agent, "get_capabilities"):
                agent_capabilities[name] = agent.get_capabilities()

        # 2. Render decomposition prompt
        # Note: We'll need a new prompt template 'goal_decomposition_plan'
        try:
            prompt = render(
                "goal_decomposition_plan",
                goal=goal,
                agent_capabilities=json.dumps(agent_capabilities, indent=2),
                context=input_data.get("context", ""),
            )

            if self.llm.is_available():
                self.logger.info("Generating decomposition plan with LLM")
                response = await self.llm.generate_async(
                    system_prompt=(
                        "You are the Vo3lk3r Goal Architect. "
                        "Decompose complex goals into steps and assign them to agents based on capabilities. "
                        "Return a valid JSON object with 'steps', 'dependencies', and 'initial_state'."
                    ),
                    user_prompt=prompt,
                    max_tokens=800,
                    json_mode=True,
                )

                plan = json.loads(response["content"])
                return {"action": "goal_decomposition", "status": "success", "plan": plan, "goal": goal}
            else:
                return {"status": "failure", "error": "LLM unavailable for goal decomposition"}

        except Exception as e:
            self.logger.error(f"Goal decomposition failed: {e}")
            return {"status": "failure", "error": str(e)}
