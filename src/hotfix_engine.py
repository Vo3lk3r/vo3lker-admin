"""
HotFixEngine for Phase 98: Dynamic Tool Re-Configuration & Hot-Fixing.

This engine is responsible for applying autonomous fixes based on
diagnoses provided by the AutonomousToolDiagnosisAgent.
"""

import json
import logging
from typing import Any

from src.errors import ErrorCategory, ExitCode, Vo3lk3rError
from src.shared_state import get_shared_state_manager

logger = logging.getLogger(__name__)


class HotFixError(Vo3lk3rError):
    """Exception raised when a hot-fix fails."""

    category = ErrorCategory.RUNTIME
    exit_code = ExitCode.GENERAL_ERROR


class HotFixEngine:
    """Engine for applying dynamic fixes to the ecosystem."""

    def __init__(self):
        self.state_manager = get_shared_state_manager()

    async def apply_fix(self, diagnosis: dict[str, Any]) -> dict[str, Any]:
        """
        Applies a fix based on the diagnosis report.

        Args:
            diagnosis: The JSON output from AutonomousToolDiagnosisAgent.

        Returns:
            A status report of the fix application.
        """
        if not diagnosis.get("self_healing_possible"):
            return {"status": "skipped", "reason": "Self-healing not possible according to diagnosis."}

        action = diagnosis.get("action", "")
        if not action:
            return {"status": "failed", "reason": "No action specified in diagnosis."}

        logger.info(f"Applying hot-fix: {action}")

        try:
            # Simple action parsing logic for Phase 98
            if action.startswith("config:"):
                return await self._apply_config_fix(action[7:])
            elif action.startswith("retry:"):
                return {"status": "suggested", "action": "retry", "parameters": action[6:].strip()}
            else:
                return {"status": "failed", "reason": f"Unknown action type: {action}"}
        except Exception as e:
            logger.error(f"Hot-fix application failed: {e}")
            return {"status": "failed", "error": str(e)}

    async def _apply_config_fix(self, config_instr: str) -> dict[str, Any]:
        """
        Applies a configuration fix (e.g., 'key=value').
        """
        if "=" not in config_instr:
            raise HotFixError(f"Invalid config instruction: {config_instr}")

        key, value = config_instr.split("=", 1)
        key = key.strip()
        value = value.strip()

        # Try to parse value as JSON if it looks like it
        try:
            if value.lower() in ("true", "false"):
                parsed_value = value.lower() == "true"
            elif value.isdigit():
                parsed_value = int(value)
            else:
                parsed_value = json.loads(value)
        except json.JSONDecodeError:
            parsed_value = value

        async with self.state_manager.transaction() as state:
            state[key] = parsed_value

        return {"status": "success", "action": f"Updated config key '{key}' to '{parsed_value}'"}


_engine: HotFixEngine | None = None


def get_hotfix_engine() -> HotFixEngine:
    """Singleton accessor for HotFixEngine."""
    global _engine
    if _engine is None:
        _engine = HotFixEngine()
    return _engine
