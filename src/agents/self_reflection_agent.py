"""
PHASE 148: Self-Reflection Agent.
Analyzes user activity, system metrics, and architectural decisions to provide
meta-recommendations for system optimization and personal workflow improvements.
"""

import logging
from typing import Any

from src.agents.base import Agent, AgentConfig
from src.governance.black_box import get_black_box
from src.llm_client import LLMClient
from src.shared_state import get_shared_state_manager

logger = logging.getLogger(__name__)


class SelfReflectionAgent(Agent):
    """
    Agent that performs deep analysis of the system's history and user interactions.
    """

    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.llm = LLMClient()
        self.black_box = get_black_box()
        self.state_manager = get_shared_state_manager()

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """
        Executes reflection over the black box events.
        """
        scope = input_data.get("scope", "all")
        time_range = input_data.get("time_range", "24h")

        # 1. Fetch data from Black Box
        black_box_events = self.black_box.get_chain()

        # 2. Filter events
        relevant_events = self._filter_events(black_box_events, scope)

        if not relevant_events:
            return {
                "status": "success",
                "reflection": "Keine relevanten Ereignisse für die Analyse gefunden.",
                "insights": [],
            }

        # 3. Build analysis prompt
        analysis_prompt = self._build_analysis_prompt(relevant_events, scope, time_range)

        # 4. Generate reflection via LLM
        try:
            reflection_raw = await self.llm.generate_async(
                system_prompt="You are VO3LK3R_REFLECTION_EXPERT. You analyze user behavior and system patterns to provide deep insights.",
                user_prompt=analysis_prompt,
                max_tokens=2000,
            )

            reflection_text = (
                reflection_raw
                if isinstance(reflection_raw, str)
                else reflection_raw.get("content", "Error generating reflection.")
            )

            # 5. Structure result
            return {
                "status": "success",
                "reflection": reflection_text,
                "event_count": len(relevant_events),
                "scope": scope,
                "insights": self._extract_insights(reflection_text),
            }

        except Exception as e:
            logger.error(f"PHASE 148: Reflection failed: {e}")
            raise

    def _extract_insights(self, text: str) -> list[str]:
        """
        Naive extraction of insights from the LLM response.
        In a real scenario, this could be more sophisticated (e.g., regex or JSON parsing).
        """
        insights = []
        lines = text.split("\n")
        for line in lines:
            line = line.strip()
            if (
                line.startswith("- ")
                or line.startswith("* ")
                or (len(line) > 0 and line[0].isdigit() and "." in line[:3])
            ):
                # Remove marker
                clean_line = line.lstrip("- *0123456789. ").strip()
                if clean_line:
                    insights.append(clean_line)
        return insights[:5]  # Limit to top 5 insights

    def _filter_events(self, events: list[dict], scope: str) -> list[dict]:
        """Filters events relevant to the reflection scope."""
        if scope == "all":
            return events[-100:]  # Limit to last 100 for context window

        user_event_types = ["user_thought", "user_decision", "user_command"]
        system_event_types = ["agent_execution_finished", "state_mutation", "scaling_event"]

        if scope == "user":
            return [e for e in events if e.get("event_type") in user_event_types][-50:]
        elif scope == "system":
            return [e for e in events if e.get("event_type") in system_event_types][-50:]

        return events[-50:]

    def _build_analysis_prompt(self, events: list[dict], scope: str, time_range: str) -> str:
        """Constructs the LLM prompt for analysis."""
        events_str = "\n".join(
            [f"- [{e['timestamp']}] {e['event_type']} ({e['agent_name']}): {str(e['details'])[:200]}" for e in events]
        )

        return f"""
Analyze the following system history for the scope '{scope}' over the last {time_range}:

HISTORY:
{events_str}

Please provide:
1. **Muster-Erkennung**: Welche wiederkehrenden Verhaltensweisen oder Probleme fallen auf?
2. **Kognitive Biases**: Gibt es Anzeichen für Tunnelblick, Over-Engineering oder Inkonsistenz in den Entscheidungen?
3. **Optimierungs-Potenzial**: Wo könnte der Workflow (Mensch oder Maschine) effizienter sein?
4. **Konkrete Empfehlungen**: Was sollte als nächstes getan werden, um die Qualität zu steigern?

Beantworte in Deutsch, präzise und kritisch.
"""

    def _get_timestamp(self) -> str:
        from datetime import datetime

        return datetime.now().isoformat()
