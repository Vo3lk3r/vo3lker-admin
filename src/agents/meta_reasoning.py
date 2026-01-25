import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime

from src.shared_state import get_shared_state_manager

logger = logging.getLogger("meta-reasoning")


@dataclass
class SwarmConflict:
    conflict_id: str
    swarms: list[str]
    resource: str
    severity: str  # LOW, MEDIUM, HIGH, CRITICAL
    status: str = "PENDING"
    resolution: str | None = None
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


class MetaReasoningEngine:
    """
    Phase 82: Swarm-based Autonomous Meta-Reasoning & Conflict Resolution.
    Handles high-level goal conflicts and resource contention between swarms.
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
        self.active_conflicts: dict[str, SwarmConflict] = {}
        self._initialized = True
        logger.info("MetaReasoningEngine (Phase 82) initialized.")

    async def detect_conflict(self, swarm_a: str, swarm_b: str, resource: str, severity: str = "MEDIUM") -> str:
        """Detect and register a conflict between two swarms."""
        conflict_id = f"conflict_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
        conflict = SwarmConflict(
            conflict_id=conflict_id, swarms=[swarm_a, swarm_b], resource=resource, severity=severity
        )
        self.active_conflicts[conflict_id] = conflict

        await self.state_manager.set(
            f"meta:conflict:{conflict_id}",
            {
                "swarms": conflict.swarms,
                "resource": conflict.resource,
                "severity": conflict.severity,
                "status": conflict.status,
            },
        )

        logger.warning(
            f"PHASE 82: Conflict DETECTED between {swarm_a} and {swarm_b} over '{resource}' (Severity: {severity})"
        )
        return conflict_id

    async def resolve_conflict(self, conflict_id: str) -> bool:
        """Apply meta-reasoning logic to resolve a detected conflict."""
        if conflict_id not in self.active_conflicts:
            logger.error(f"PHASE 82: Conflict ID {conflict_id} not found.")
            return False

        conflict = self.active_conflicts[conflict_id]
        conflict.status = "RESOLVING"

        # Simulated Meta-Reasoning Logic
        # In a real scenario, this would involve LLM-based goal analysis
        resolution_strategy = "PRIORITY_BYPASS" if conflict.severity == "CRITICAL" else "RESOURCE_SHARING"

        logger.info(f"PHASE 82: Resolving conflict {conflict_id} using strategy: {resolution_strategy}")
        await asyncio.sleep(0.5)  # Simulate reasoning time

        conflict.status = "RESOLVED"
        conflict.resolution = resolution_strategy

        await self.state_manager.set(
            f"meta:conflict:{conflict_id}",
            {"status": "RESOLVED", "resolution": resolution_strategy, "resolved_at": datetime.now().isoformat()},
        )

        logger.info(f"PHASE 82: Conflict {conflict_id} RESOLVED.")
        return True

    async def get_active_conflicts(self) -> list[SwarmConflict]:
        """Return all currently active (unresolved) conflicts."""
        return [c for c in self.active_conflicts.values() if c.status != "RESOLVED"]


def get_meta_reasoning_engine():
    return MetaReasoningEngine()
