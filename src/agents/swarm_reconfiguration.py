from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from src.agents.swarm_evolution import SwarmDNA, get_swarm_evolution_engine
from src.logging_config import get_logger
from src.shared_state import get_shared_state_manager

logger = get_logger(__name__)


@dataclass
class ReconfigurationEvent:
    """Represents a swarm reconfiguration event."""

    domain: str
    trigger: str
    old_dna: SwarmDNA
    new_dna: SwarmDNA
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


class SwarmReconfigurationEngine:
    """
    Phase 72: Neural Swarm Self-Reconfiguration.
    Enables dynamic, just-in-time reconfiguration of swarm DNA based on operational needs.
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
        self.evolution_engine = get_swarm_evolution_engine()
        self.state_manager = get_shared_state_manager()
        self.reconfiguration_history: list[ReconfigurationEvent] = []
        self._initialized = True
        logger.info("SwarmReconfigurationEngine (Phase 72) initialized.")

    async def reconfigure_swarm(self, domain: str, operational_context: dict[str, Any]) -> SwarmDNA | None:
        """
        Dynamically reconfigure a swarm's DNA based on current operational context.
        Triggers: High latency, error spikes, or high goal complexity.
        """
        dna = self.evolution_engine.get_swarm_dna(domain)
        old_dna_copy = SwarmDNA(
            version=dna.version,
            roles=list(dna.roles),
            coordination_protocol=dna.coordination_protocol,
            autonomy_level=dna.autonomy_level,
            specialization_weights=dict(dna.specialization_weights),
            last_evolved=dna.last_evolved,
        )

        logger.info(f"PHASE 72: Analyzing operational context for swarm: {domain}...")

        needs_reconfiguration = False
        reason = ""

        # Example triggers
        load = operational_context.get("system_load", 0.0)
        error_rate = operational_context.get("error_rate", 0.0)
        complexity = operational_context.get("task_complexity", 0.5)

        if load > 0.8:
            # High load: Switch to more efficient protocol and increase speed weight
            dna.coordination_protocol = "high_performance_async"
            dna.specialization_weights["speed"] = min(1.0, dna.specialization_weights.get("speed", 0.5) + 0.2)
            needs_reconfiguration = True
            reason = "high_system_load"

        if error_rate > 0.1:
            # High error rate: Add 'validator' role and increase accuracy weight
            if "validator" not in dna.roles:
                dna.roles.append("validator")
            dna.specialization_weights["accuracy"] = min(1.0, dna.specialization_weights.get("accuracy", 0.8) + 0.1)
            dna.autonomy_level = max(0.2, dna.autonomy_level - 0.1)  # Reduce autonomy for safety
            needs_reconfiguration = True
            reason = "high_error_rate"

        if complexity > 0.9:
            # High complexity: Add 'architect' role and increase creativity
            if "architect" not in dna.roles:
                dna.roles.append("architect")
            dna.specialization_weights["creativity"] = min(1.0, dna.specialization_weights.get("creativity", 0.5) + 0.2)
            needs_reconfiguration = True
            reason = "high_task_complexity"

        if needs_reconfiguration:
            dna.version = f"{dna.version}-reconfigured-{reason}"
            event = ReconfigurationEvent(domain, reason, old_dna_copy, dna)
            self.reconfiguration_history.append(event)
            logger.info(f"PHASE 72: Swarm '{domain}' reconfigured due to {reason}. New version: {dna.version}")

            # Persist reconfiguration state
            await self.state_manager.set(
                f"swarm:{domain}:reconfiguration",
                {"event": reason, "timestamp": event.timestamp, "new_version": dna.version},
            )

            return dna

        return None


def get_swarm_reconfiguration_engine() -> SwarmReconfigurationEngine:
    return SwarmReconfigurationEngine()
