"""
PHASE 147: User Activity Observer.
Integrates user interactions (thoughts, decisions, commands) into the system's Black Box
for future AI-driven self-analysis.
"""

import logging
from typing import Any

from src.governance.black_box import get_black_box

logger = logging.getLogger("UserObserver")


class UserObserver:
    """
    Observer class to capture user-side context and persist it in the Black Box.
    """

    def __init__(self):
        self.black_box = get_black_box()

    def record_thought(self, thought: str, context: dict[str, Any] | None = None):
        """Records a user's reasoning or hypothesis."""
        self.black_box.record_event(
            event_type="user_thought", agent_name="User", details={"thought": thought, "context": context or {}}
        )
        logger.info(f"PHASE 147: User thought recorded: {thought[:50]}...")

    def record_decision(self, decision: str, rationale: str):
        """Records a specific design or architectural decision."""
        self.black_box.record_event(
            event_type="user_decision", agent_name="User", details={"decision": decision, "rationale": rationale}
        )
        logger.info(f"PHASE 147: User decision recorded: {decision}")

    def record_command(self, command: str, purpose: str):
        """Records a terminal command executed by the user."""
        self.black_box.record_event(
            event_type="user_command", agent_name="User", details={"command": command, "purpose": purpose}
        )
        logger.info(f"PHASE 147: User command recorded: {command}")

    def record_activity(self, activity_type: str, details: dict[str, Any]):
        """Records general activity (file open, project switch, etc.)."""
        self.black_box.record_event(
            event_type="user_activity", agent_name="User", details={"activity_type": activity_type, **details}
        )
        logger.info(f"PHASE 147: User activity recorded: {activity_type}")


# Singleton
_user_observer = None


def get_user_observer():
    global _user_observer
    if _user_observer is None:
        _user_observer = UserObserver()
    return _user_observer
