"""
Phase 79: Swarm-based Global Equilibrium Interlock.
Monitors the global ecosystem for alignment drift and triggers emergency stops or stabilization.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import structlog

from src.shared_state import get_shared_state_manager

logger = structlog.get_logger(__name__)


@dataclass
class EquilibriumStatus:
    is_stable: bool
    drift_score: float
    last_check: str = field(default_factory=lambda: datetime.now().isoformat())
    active_interlocks: list[str] = field(default_factory=list)


class InterlockEngine:
    """
    Engine for global equilibrium monitoring and interlock triggering.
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
        self.status = EquilibriumStatus(is_stable=True, drift_score=0.0)
        self._initialized = True
        logger.info("InterlockEngine (Phase 79) initialized.")

    async def check_equilibrium(self, swarm_data: list[dict[str, Any]]) -> EquilibriumStatus:
        """Analyze swarm data to determine global stability."""
        total_drift = 0.0
        for swarm in swarm_data:
            # Simple drift calculation: high error rates or low confidence contribute to drift
            error_rate = swarm.get("error_rate", 0.0)
            trust_score = swarm.get("trust_score", 1.0)
            total_drift += error_rate + (1.0 - trust_score)

        avg_drift = total_drift / len(swarm_data) if swarm_data else 0.0

        is_stable = avg_drift < 0.3
        active_interlocks = []

        if not is_stable:
            active_interlocks.append("global_pause")
            logger.warning(f"PHASE 79: GLOBAL INSTABILITY DETECTED! Drift: {avg_drift:.2f}")

        self.status = EquilibriumStatus(is_stable=is_stable, drift_score=avg_drift, active_interlocks=active_interlocks)

        await self.state_manager.set(
            "global:equilibrium",
            {"is_stable": is_stable, "drift_score": avg_drift, "timestamp": self.status.last_check},
        )

        return self.status

    async def trigger_emergency_stop(self, reason: str):
        """Manually trigger a global emergency stop."""
        self.status.is_stable = False
        if "emergency_stop" not in self.status.active_interlocks:
            self.status.active_interlocks.append("emergency_stop")

        logger.error(f"PHASE 79: EMERGENCY STOP TRIGGERED. Reason: {reason}")
        await self.state_manager.set("global:interlock:status", "HALTED")
        await self.state_manager.set("global:interlock:reason", reason)


def get_interlock_engine() -> InterlockEngine:
    return InterlockEngine()
