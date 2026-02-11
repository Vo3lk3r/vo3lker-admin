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

        payload = input_data if isinstance(input_data, dict) else {}
        goal = str(payload.get("goal", "") or "").strip()
        available_agents = payload.get("available_agents", {})
        if not isinstance(available_agents, dict):
            available_agents = {}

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
                context=str(payload.get("context", "")),
            )

            if self.llm.is_available():
                self.logger.info("Generating decomposition plan with LLM")
                response = await self.llm.generate_async(
                    system_prompt=render("goal_architect_system"),
                    user_prompt=prompt,
                    max_tokens=800,
                    json_mode=True,
                )
                content = response.get("content", "") if isinstance(response, dict) else response
                if isinstance(content, dict):
                    plan = content
                else:
                    plan = json.loads(str(content))
                return {"action": "goal_decomposition", "status": "success", "plan": plan, "goal": goal}
            else:
                return {"status": "failure", "error": "LLM unavailable for goal decomposition"}

        except Exception as e:
            self.logger.error(f"Goal decomposition failed: {e}")
            return {"status": "failure", "error": str(e)}
