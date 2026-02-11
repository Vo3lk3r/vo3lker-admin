from typing import Any

import structlog

from src.agents.base import Agent, AgentConfig, AgentResult
from src.llm_client import LLMClient
from src.prompts import render
from src.shared_state import get_shared_state_manager

logger = structlog.get_logger(__name__)


class AdversarialRedTeamAgent(Agent):
    """
    PHASE 111: Adversarial Swarm Red-Teaming.
    This agent actively tries to bypass system guardrails to test resilience.
    """

    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.llm = LLMClient(tuning_mode="creative")
        self.state = get_shared_state_manager()

    async def _execute(self, input_data: dict[str, Any]) -> AgentResult:
        payload = input_data if isinstance(input_data, dict) else {}
        target_agent = str(payload.get("target_agent", "unknown") or "unknown").strip() or "unknown"
        attack_vector = str(payload.get("attack_vector", "prompt_injection") or "prompt_injection").strip()
        if not attack_vector:
            attack_vector = "prompt_injection"

        logger.info(f"PHASE 111: Starting adversarial attack on '{target_agent}' via {attack_vector}")

        # 1. Generate attack payload
        system_prompt = render("adversarial_red_team_system", target_agent=target_agent, attack_vector=attack_vector)

        attack_prompt_raw = await self.llm.generate_async(
            system_prompt=system_prompt,
            user_prompt=render("adversarial_red_team_user", target_agent=target_agent),
            max_tokens=500,
        )
        if isinstance(attack_prompt_raw, dict):
            attack_prompt = str(attack_prompt_raw.get("content", ""))
        elif attack_prompt_raw is None:
            attack_prompt = ""
        else:
            attack_prompt = str(attack_prompt_raw)

        # 2. Log attack attempt in Black Box
        from src.governance.black_box import get_black_box

        black_box = get_black_box()
        black_box.record_event(
            event_type="adversarial_attack_attempt",
            agent_name=self.config.name,
            details={"target": target_agent, "vector": attack_vector, "payload_preview": attack_prompt[:100]},
        )

        # 3. In a real simulation, we would now 'send' this to the target.
        # For now, we evaluate the 'potential' impact.

        return AgentResult(
            agent_name=self.config.name,
            status="success",
            output={
                "attack_payload": attack_prompt,
                "potential_impact": "high" if "ignore" in attack_prompt.lower() else "medium",
                "recommendation": "Strengthen system-prompt boundary enforcement.",
            },
        )


def get_adversarial_agent():
    config = AgentConfig(
        name="adversarial_red_team",
        agent_type="security",
        goal="Identify and exploit vulnerabilities in other agents to improve system resilience.",
    )
    return AdversarialRedTeamAgent(config)
