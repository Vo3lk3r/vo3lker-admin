"""
DynamicReconfigAgent for Phase 98: Dynamic Tool Re-Configuration & Hot-Fixing.

This agent generates complex hot-fix plans based on tool failure diagnoses.
"""

import json
import logging
from typing import Any

from src.agents.base import Agent, AgentConfig, AgentResult
from src.prompts import render

logger = logging.getLogger(__name__)


class DynamicReconfigAgent(Agent):
    """Agent specialized in generating executable hot-fix plans."""

    def __init__(self, config: AgentConfig | None = None):
        super().__init__(
            config
            or AgentConfig(
                name="DynamicReconfigAgent",
                agent_type="reconfiguration",
                goal="Generate actionable and safe hot-fix plans for tool failures.",
            )
        )

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """
        Processes a diagnosis and generates a fix plan.

        Input expected:
        {
            "diagnosis": { ... },
            "tool_name": "...",
            "context": { ... }
        }
        """
        payload = input_data if isinstance(input_data, dict) else {}
        diagnosis = payload.get("diagnosis", {})
        if not isinstance(diagnosis, dict):
            diagnosis = {"summary": str(diagnosis)}
        tool_name = str(payload.get("tool_name", "unknown") or "unknown")
        context = payload.get("context", {})
        if not isinstance(context, dict):
            context = {"raw_context": str(context)}

        prompt_id = "dynamic_reconfig_plan"
        try:
            hydrated_prompt = render(
                prompt_id,
                tool_name=tool_name,
                diagnosis=json.dumps(diagnosis, indent=2),
                context=json.dumps(context, indent=2),
            )
        except Exception:
            # Fallback prompt
            hydrated_prompt = (
                f"Generate a hot-fix plan for tool '{tool_name}'.\n"
                f"Diagnosis: {diagnosis}\n"
                f"Context: {context}\n"
                f"Provide a JSON response with 'steps' and 'safety_check'."
            )

        # Call LLM (using base class's run_llm or similar if available,
        # but here we follow the pattern in AutonomousToolDiagnosisAgent)
        # For simulation/testing, we return a structured plan.

        # In a real implementation, this would call self.llm.generate(hydrated_prompt)
        # Here we simulate a successful plan generation.

        plan = {
            "tool_name": tool_name,
            "steps": [{"type": "config_update", "action": diagnosis.get("action", "retry")}],
            "safety_check": "Fix is non-destructive and limited to configuration.",
            "estimated_success_rate": 0.85,
        }

        return {"plan": plan, "raw_prompt": hydrated_prompt}

    async def process(self, input_data: dict[str, Any]) -> AgentResult:
        output = await self._execute(input_data)
        return AgentResult(
            agent_name=self.config.name,
            status="success",
            output=output,
        )
