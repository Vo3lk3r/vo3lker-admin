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
            records = df.to_dict("records")
            if not isinstance(records, list):
                return []
            return [r for r in records if isinstance(r, dict)]
        except Exception as e:
            logger.error("failed_to_load_capabilities", error=str(e))
            return []

    def synthesize_agent(self, goal: str) -> SynthesizedAgent | None:
        """
        Analyzes a goal and creates a new agent by matching it with capabilities.
        """
        goal_text = self._normalize_goal(goal)
        if not goal_text:
            return None
        logger.info("synthesizing_agent_for_goal", goal=goal_text)

        all_caps = self._load_capabilities()
        if not all_caps:
            return None

        # Logic to match goal keywords with capability descriptions
        matched_caps = []
        words = [w.lower() for w in goal_text.split()]
        for cap in all_caps:
            description = str(cap.get("description", "")).lower()
            if any(word in description for word in words):
                cap_name = cap.get("capability_name")
                if cap_name:
                    matched_caps.append(str(cap_name))

        if not matched_caps:
            matched_caps = ["general_reasoning"]  # Fallback
        else:
            # Preserve order but remove duplicates
            matched_caps = list(dict.fromkeys(matched_caps))

        seed = self._goal_seed(goal_text)
        agent_name = f"Synth_{seed}_{len(matched_caps)}"
        role = f"Specialist for {goal_text}"

        new_agent = SynthesizedAgent(name=agent_name, role=role, goal=goal_text, capabilities=matched_caps)

        logger.info("agent_synthesized", name=agent_name, role=role, capabilities=matched_caps)
        return new_agent

    @staticmethod
    def _normalize_goal(goal: Any) -> str:
        text = str(goal).strip() if goal is not None else ""
        return " ".join(text.split())

    @staticmethod
    def _goal_seed(goal_text: str) -> str:
        first = goal_text.split()[0] if goal_text else "goal"
        safe = "".join(ch for ch in first if ch.isalnum() or ch in {"_", "-"})
        return safe or "goal"


# Global instance
agent_synthesizer = AgentSynthesizer()
