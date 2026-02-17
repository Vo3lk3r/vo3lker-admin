"""
PHASE 152: Daily Summary Agent.
Synthesizes logs, git history, and user activity into a daily strategic report.
"""

import logging
from typing import Any

from src.agents.base import Agent
from src.governance.black_box import get_black_box
from src.llm_client import LLMClient
from src.utils.git_storyteller import GitStoryteller

logger = logging.getLogger(__name__)


class DailySummaryAgent(Agent):
    """
    Agent that provides a holistic daily summary and optimization suggestions.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.llm = LLMClient()
        self.black_box = get_black_box()
        self.storyteller = GitStoryteller()

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """
        Executes the daily synthesis.
        """
        time_range = input_data.get("time_range", "24h")

        # 1. Get the narrative from GitStoryteller
        story = await self.storyteller.tell_story(since=time_range)

        # 2. Get recent user activities from Black Box
        activities = self._get_recent_activities()

        # 3. Get system performance/health (simulated or from benchmarks)
        health_status = self._get_system_health()

        # 4. Synthesize strategic report
        prompt = f"""
Create a strategic Daily Summary and Optimization Report.

TECHNICAL NARRATIVE:
{story}

RECENT USER ACTIVITIES:
{activities}

SYSTEM HEALTH:
{health_status}

Please provide:
1. **Executive Summary**: A high-level overview of the progress.
2. **Optimization Potential**: Where can the user or the system be more efficient?
3. **Project Alignment**: Are the current actions leading towards the stated goals?
4. **Actionable Next Steps**: Concrete tasks for tomorrow.

Write in German, motivational and precise.
"""

        try:
            report_raw = await self.llm.generate_async(
                system_prompt="You are VO3LK3R_STRATEGIST. You help the user master their projects and laptop efficiency.",
                user_prompt=prompt,
                max_tokens=2500,
            )

            report = (
                report_raw if isinstance(report_raw, str) else report_raw.get("content", "Error generating report.")
            )

            return {
                "status": "success",
                "report": report,
                "story_used": story[:200] + "...",
                "activity_count": len(activities.split("\n")),
            }

        except Exception as e:
            logger.error(f"PHASE 152: Daily summary failed: {e}")
            raise

    def _get_recent_activities(self) -> str:
        events = self.black_box.get_chain()
        # Filter for user activities and thoughts
        relevant = [
            e
            for e in events
            if e.get("event_type") in ["user_thought", "user_decision", "user_command", "user_activity"]
        ]
        if not relevant:
            return "Keine Aktivitäten aufgezeichnet."

        return "\n".join([f"- [{e['event_type']}] {str(e['details'])}" for e in relevant[-20:]])

    def _get_system_health(self) -> str:
        # In a real scenario, this would read benchmarks.yml or metrics
        return "System-Integrität: 100%, Pass-Rate: 46.4%, P95 Latency: 31.9s"
