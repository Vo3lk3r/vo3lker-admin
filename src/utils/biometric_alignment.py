"""
Phase 110: Biometric Alignment (Dynamic Prompting).
Adapts agent prompts based on user coding style and preferences.
"""

import logging
from typing import Any

from src.memory.manager import get_memory_manager

logger = logging.getLogger("BiometricAlignment")


class BiometricAlignment:
    """
    Analyzes user interactions to personalize and align agent outputs.
    """

    def __init__(self, memory_manager=None):
        self.memory = memory_manager or get_memory_manager()
        self._user_profile: dict[str, Any] = {
            "coding_style": "standard",  # 'terse', 'verbose', 'functional', 'oop'
            "tone": "professional",  # 'casual', 'formal', 'direct'
            "preferred_libraries": [],
        }
        self._load_profile()

    def _load_profile(self):
        """
        Learns user preferences from memory.
        """
        # Search memory for user interactions or feedback
        feedback = self.memory.search(query="user feedback coding style preference", limit=10)
        if not isinstance(feedback, list):
            feedback = []
        if feedback:
            # Simple heuristic: look for keywords in feedback
            contents = [str(getattr(item, "content", "")).lower() for item in feedback]
            all_content = " ".join([c for c in contents if c])

            if "terse" in all_content or "short" in all_content:
                self._user_profile["coding_style"] = "terse"
            elif "verbose" in all_content or "detail" in all_content:
                self._user_profile["coding_style"] = "verbose"

            if "casual" in all_content:
                self._user_profile["tone"] = "casual"
            elif "formal" in all_content:
                self._user_profile["tone"] = "formal"

        logger.info(f"Loaded biometric profile: {self._user_profile}")

    def align_prompt(self, base_prompt: str) -> str:
        """
        Modifies a prompt to align with the user's profile.
        """
        base_prompt = str(base_prompt or "")
        coding_style = str(self._user_profile.get("coding_style", "standard"))
        tone = str(self._user_profile.get("tone", "professional"))
        style_instructions = ""
        if coding_style == "terse":
            style_instructions = " Keep code examples as concise as possible."
        elif coding_style == "verbose":
            style_instructions = " Provide detailed comments and explanations in code examples."

        tone_instructions = f" Use a {tone} tone."

        aligned_prompt = f"{base_prompt}\n\n[Alignment Instructions]:{style_instructions}{tone_instructions}"
        return aligned_prompt


# Singleton
_alignment = None


def get_biometric_alignment():
    global _alignment
    if _alignment is None:
        _alignment = BiometricAlignment()
    return _alignment
