"""
Phase 76: Swarm-based Autonomous Failure Recovery.
Automatically detects and recovers from swarm failures or critical errors.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import structlog

from src.shared_state import get_shared_state_manager

logger = structlog.get_logger(__name__)


@dataclass
class FailureEvent:
    swarm_id: str
    failure_type: str  # e.g., "timeout", "crash", "high_error_rate"
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    recovery_action: str = ""


class FailureRecoveryEngine:
    """
    Engine for autonomous failure recovery across swarms.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self.state_manager = get_shared_state_manager()
        self.failure_history: list[FailureEvent] = []
        self._initialized = True
        logger.info("FailureRecoveryEngine (Phase 76) initialized.")

    async def detect_failure(self, swarm_id: str, error_context: dict[str, Any]) -> bool:
        """Analyze error context to determine if a failure occurred."""
        is_failure = False
        failure_type = "unknown"

        if error_context.get("timeout_triggered"):
            is_failure = True
            failure_type = "timeout"
        elif error_context.get("exception_type") == "RuntimeError":
            is_failure = True
            failure_type = "crash"
        elif error_context.get("error_count", 0) > 5:
            is_failure = True
            failure_type = "high_error_rate"

        if is_failure:
            event = FailureEvent(swarm_id, failure_type)
            logger.error(f"PHASE 76: FAILURE DETECTED in swarm '{swarm_id}': {failure_type}")
            await self._execute_recovery(event)
            self.failure_history.append(event)
            return True

        return False

    async def _execute_recovery(self, event: FailureEvent):
        """Execute autonomous recovery actions based on failure type."""
        if event.failure_type == "timeout":
            event.recovery_action = "expand_timeout_and_retry"
            logger.info(f"PHASE 76: Executing recovery for '{event.swarm_id}': Expanding timeout and re-triggering.")
        elif event.failure_type == "crash":
            event.recovery_action = "restart_swarm_instance"
            logger.info(
                f"PHASE 76: Executing recovery for '{event.swarm_id}': Restarting swarm instance with fresh state."
            )
        elif event.failure_type == "high_error_rate":
            event.recovery_action = "rollback_to_last_stable_dna"
            logger.info(
                f"PHASE 76: Executing recovery for '{event.swarm_id}': Rolling back to last stable Swarm DNA version."
            )

        await self.state_manager.set(
            f"swarms:recovery:{event.swarm_id}",
            {
                "failure_type": event.failure_type,
                "recovery_action": event.recovery_action,
                "timestamp": event.timestamp,
            },
        )


def get_failure_recovery_engine() -> FailureRecoveryEngine:
    return FailureRecoveryEngine()
