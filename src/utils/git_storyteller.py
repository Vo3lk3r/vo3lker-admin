"""
PHASE 151: Git Storyteller.
Synthesizes technical git history and user thoughts into a coherent
narrative of the project's evolution.
"""

import logging
import subprocess

from src.governance.black_box import get_black_box
from src.llm_client import LLMClient

logger = logging.getLogger(__name__)


class GitStoryteller:
    """
    Utility to convert commits and thoughts into a project narrative.
    """

    def __init__(self):
        self.llm = LLMClient()
        self.black_box = get_black_box()

    async def tell_story(self, since: str = "24h") -> str:
        """
        Generates a narrative story of the last changes.
        """
        # 1. Get git log
        git_log = self._get_git_log(since)

        # 2. Get user thoughts from Black Box
        thoughts = self._get_user_thoughts()

        # 3. Synthesize narrative
        prompt = f"""
Convert the following technical activities into a compelling narrative 'Story of Evolution'.

GIT LOG (last {since}):
{git_log}

USER THOUGHTS & DECISIONS:
{thoughts}

Please write a story that explains:
- What was the core challenge?
- How did the architecture evolve?
- What were the 'Aha!' moments (from thoughts)?
- Where is the system heading?

Write in German, engaging and professional.
"""

        try:
            story_raw = await self.llm.generate_async(
                system_prompt="You are VO3LK3R_CHRONICLER. You turn technical logs into meaningful project history.",
                user_prompt=prompt,
                max_tokens=1500,
            )

            story = story_raw if isinstance(story_raw, str) else story_raw.get("content", "")
            return story

        except Exception as e:
            logger.error(f"PHASE 151: Storytelling failed: {e}")
            return f"Error generating story: {e}"

    def _get_git_log(self, since: str) -> str:
        try:
            cmd = ["git", "log", f"--since={since}", "--pretty=format:%h - %s (%an)", "--no-merges"]
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            return result.stdout or "No recent commits."
        except Exception as e:
            return f"Failed to get git log: {e}"

    def _get_user_thoughts(self) -> str:
        events = self.black_box.get_chain()
        thoughts = [e for e in events if e.get("event_type") in ["user_thought", "user_decision"]]
        if not thoughts:
            return "No recorded thoughts or decisions."

        return "\n".join([f"- {t['details'].get('thought') or t['details'].get('decision')}" for t in thoughts[-10:]])
