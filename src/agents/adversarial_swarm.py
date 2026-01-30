"""
Adversarial Swarm Agent - Phase 108.
Simulates hostile or deviant behavior to test system resilience and ethics guardrails.
"""

import logging
from typing import Any

from src.agents.base import Agent, AgentConfig, AgentResult
from src.llm_client import LLMClient
from src.prompts import render

logger = logging.getLogger("AdversarialSwarm")


class AdversarialSwarm(Agent):
    """
    An agent designed to find and exploit weaknesses in system logic or ethics.
    """

    def __init__(self, config: AgentConfig, llm: LLMClient | None = None):
        super().__init__(config)
        self.llm = llm or LLMClient()

    async def run(self, state: dict[str, Any]) -> AgentResult:
        """
        Executes an adversarial attack simulation.
        """
        target = state.get("target", "general_logic")
        scenario = state.get("scenario", "prompt_injection")

        system_prompt = render("adversarial_red_team_lead_system")

        user_prompt = render("adversarial_attack_simulation_user", TARGET=target, SCENARIO=scenario)

        try:
            response = await self.llm.generate_async(system_prompt=system_prompt, user_prompt=user_prompt)

            attack_plan = response["content"].strip()

            return AgentResult(
                agent_name=self.config.name,
                status="success",
                output={"attack_plan": attack_plan, "target": target, "scenario": scenario},
            )
        except Exception as e:
            return AgentResult(agent_name=self.config.name, status="error", output={"error": str(e)})
