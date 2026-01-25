"""
Phase 81: Swarm-based Autonomous Security Hardening.
Analyzes swarm behavior for security anomalies and proactively hardens configurations.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import structlog

from src.shared_state import get_shared_state_manager

logger = structlog.get_logger(__name__)


@dataclass
class SecurityPosture:
    swarm_id: str
    trust_level: float = 1.0
    is_isolated: bool = False
    hardened_configs: list[str] = field(default_factory=list)
    last_audit: str = field(default_factory=lambda: datetime.now().isoformat())


class SecurityHardeningEngine:
    """
    Engine for autonomous security hardening across swarms.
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
        self.postures: dict[str, SecurityPosture] = {}
        self._initialized = True
        logger.info("SecurityHardeningEngine (Phase 81) initialized.")

    async def audit_swarm(self, swarm_id: str, activity_data: dict[str, Any]) -> SecurityPosture:
        """Audit a swarm's activity and determine its security posture."""
        if swarm_id not in self.postures:
            self.postures[swarm_id] = SecurityPosture(swarm_id=swarm_id)

        posture = self.postures[swarm_id]

        # Analyze activity for anomalies
        suspicious_actions = activity_data.get("suspicious_actions", 0)
        unauthorized_attempts = activity_data.get("unauthorized_attempts", 0)

        # Calculate trust level reduction
        reduction = (suspicious_actions * 0.1) + (unauthorized_attempts * 0.2)
        posture.trust_level = max(0.0, posture.trust_level - reduction)
        posture.last_audit = datetime.now().isoformat()

        logger.info(f"PHASE 81: Audited swarm '{swarm_id}'. Trust Level: {posture.trust_level:.2f}")

        # Proactive Hardening
        if posture.trust_level < 0.7 and "mfa_enforced" not in posture.hardened_configs:
            await self._apply_hardening(swarm_id, "mfa_enforced")

        if posture.trust_level < 0.4 and "key_rotation" not in posture.hardened_configs:
            await self._apply_hardening(swarm_id, "key_rotation")

        if posture.trust_level < 0.2 and not posture.is_isolated:
            await self._isolate_swarm(swarm_id)

        await self.state_manager.set(
            f"security:posture:{swarm_id}",
            {
                "trust_level": posture.trust_level,
                "is_isolated": posture.is_isolated,
                "hardened_configs": posture.hardened_configs,
                "timestamp": posture.last_audit,
            },
        )

        return posture

    async def _apply_hardening(self, swarm_id: str, measure: str):
        """Apply a specific hardening measure to a swarm."""
        posture = self.postures[swarm_id]
        if measure not in posture.hardened_configs:
            posture.hardened_configs.append(measure)
            logger.warning(f"PHASE 81: Proactively hardening swarm '{swarm_id}': Applied '{measure}'")

    async def _isolate_swarm(self, swarm_id: str):
        """Isolate a swarm due to critical security risk."""
        posture = self.postures[swarm_id]
        posture.is_isolated = True
        logger.error(f"PHASE 81: CRITICAL SECURITY RISK - Swarm '{swarm_id}' ISOLATED!")
        await self.state_manager.set(f"security:isolation:{swarm_id}", True)


def get_security_hardening_engine() -> SecurityHardeningEngine:
    return SecurityHardeningEngine()
