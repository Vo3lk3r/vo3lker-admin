from pathlib import Path
from typing import Any

import pandas as pd
import structlog

from src.agents.base import Agent, AgentConfig

logger = structlog.get_logger(__name__)


class SynthesizedAgent(Agent):
    """
    An agent dynamically created at runtime based on synthesized DNA.
    """

    def __init__(self, name: str, role: str, goal: str, capabilities: list[str]):
        config = AgentConfig(name=name, agent_type="synthesized", goal=goal, capabilities=capabilities)
        super().__init__(config=config)
        self.role = role

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        # Implementation would use the synthesized prompt to drive an LLM
        logger.info("synthesized_agent_execution", agent=self.config.name, role=self.role)
        return {"status": "success", "synthesized_output": f"Executed as {self.role}"}


class AgentSynthesizer:
    """
    Dynamically creates new agent roles at runtime by combining atomic capabilities.
    """

    def __init__(self):
        self.root_dir = Path(__file__).parent.parent.parent
        self.capabilities_file = self.root_dir / "docs" / "ssot" / "capabilities.csv"

    def _load_capabilities(self) -> list[dict[str, Any]]:
        if not self.capabilities_file.exists():
            return []
        try:
            df = pd.read_csv(self.capabilities_file)
            return df.to_dict("records")
        except Exception as e:
            logger.error("failed_to_load_capabilities", error=str(e))
            return []

    def synthesize_agent(self, goal: str) -> SynthesizedAgent | None:
        """
        Analyzes a goal and creates a new agent by matching it with capabilities.
        """
        logger.info("synthesizing_agent_for_goal", goal=goal)

        all_caps = self._load_capabilities()
        if not all_caps:
            return None

        # Logic to match goal keywords with capability descriptions
        matched_caps = []
        for cap in all_caps:
            if any(word.lower() in str(cap.get("description", "")).lower() for word in goal.split()):
                matched_caps.append(cap.get("capability_name"))

        if not matched_caps:
            matched_caps = ["general_reasoning"]  # Fallback

        agent_name = f"Synth_{goal.split()[0]}_{len(matched_caps)}"
        role = f"Specialist for {goal}"

        new_agent = SynthesizedAgent(name=agent_name, role=role, goal=goal, capabilities=matched_caps)

        logger.info("agent_synthesized", name=agent_name, role=role, capabilities=matched_caps)
        return new_agent


# Global instance
agent_synthesizer = AgentSynthesizer()
