from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from src.logging_config import get_logger
from src.meta_intelligence import get_meta_synthesizer
from src.purpose_engine import get_purpose_engine

logger = get_logger(__name__)


@dataclass
class SwarmDNA:
    """The 'genetic code' of a specialized swarm."""

    version: str
    roles: list[str]
    coordination_protocol: str
    autonomy_level: float  # 0.0 to 1.0
    specialization_weights: dict[str, float]
    last_evolved: str = field(default_factory=lambda: datetime.now().isoformat())


class SwarmEvolutionEngine:
    """
    Phase 71: Autonomous Neural Swarm Evolution.
    Evolves swarm structures and protocols based on Meta-Intelligence insights.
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
        self.meta_synthesizer = get_meta_synthesizer()
        self.purpose_engine = get_purpose_engine()
        self.swarm_dnas: dict[str, SwarmDNA] = {}
        self.evolution_history: list[dict[str, Any]] = []
        self._initialized = True
        logger.info("SwarmEvolutionEngine (Phase 71) initialized.")

    def get_swarm_dna(self, domain: str) -> SwarmDNA:
        """Get or initialize DNA for a specific domain."""
        if domain not in self.swarm_dnas:
            self.swarm_dnas[domain] = SwarmDNA(
                version="v1.0.0-baseline",
                roles=["researcher", "analyst", "synthesizer"],
                coordination_protocol="sequential_consensus",
                autonomy_level=0.5,
                specialization_weights={"accuracy": 0.8, "speed": 0.5, "creativity": 0.5},
            )
        return self.swarm_dnas[domain]

    async def evolve_swarm(self, domain: str) -> SwarmDNA:
        """
        Trigger autonomous evolution for a swarm based on Meta-Insights.
        """
        dna = self.get_swarm_dna(domain)
        insights = self.meta_synthesizer.insights

        # Filter insights relevant to this domain or general efficiency
        relevant_insights = [i for i in insights if i.impact_area in ["efficiency", "accuracy", "alignment"]]

        if not relevant_insights:
            logger.info(f"No relevant insights for evolving swarm: {domain}")
            return dna

        logger.info(f"PHASE 71: Evolving swarm DNA for domain: {domain} using {len(relevant_insights)} insights.")

        # In a real scenario, an LLM would analyze insights and propose DNA changes.
        # Here we simulate the evolution logic.

        new_version = f"v{int(dna.version[1]) + 1}.0.0-evolved"
        new_roles = list(dna.roles)
        new_protocol = dna.coordination_protocol
        new_autonomy = dna.autonomy_level
        new_weights = dict(dna.specialization_weights)

        for insight in relevant_insights:
            if "efficiency" in insight.pattern_description.lower():
                new_protocol = "parallel_asynchronous"
                new_weights["speed"] += 0.1
                new_autonomy += 0.05
            if "success rate" in insight.pattern_description.lower():
                if "specialist" not in new_roles:
                    new_roles.append("specialist")
                new_weights["accuracy"] += 0.05

        # Cap values
        new_autonomy = min(1.0, new_autonomy)
        for k in new_weights:
            new_weights[k] = min(1.0, new_weights[k])

        evolved_dna = SwarmDNA(
            version=new_version,
            roles=new_roles,
            coordination_protocol=new_protocol,
            autonomy_level=new_autonomy,
            specialization_weights=new_weights,
        )

        # Validate with Purpose Engine
        alignment = self.purpose_engine.alignment_monitor.check_alignment(
            action=f"Evolve Swarm DNA for {domain} to {new_version}",
            reasoning=f"Based on Meta-Insights: {[i.pattern_description for i in relevant_insights]}",
        )

        if alignment["alignment_score"] > 0.7:
            self.swarm_dnas[domain] = evolved_dna
            self.evolution_history.append(
                {
                    "timestamp": datetime.now().isoformat(),
                    "domain": domain,
                    "old_version": dna.version,
                    "new_version": new_version,
                    "insights_used": [i.id for i in relevant_insights],
                }
            )
            logger.info(f"PHASE 71: Swarm {domain} successfully evolved to {new_version}")
            return evolved_dna
        else:
            logger.warning(f"PHASE 71: Swarm evolution for {domain} blocked by alignment monitor.")
            return dna


def get_swarm_evolution_engine() -> SwarmEvolutionEngine:
    """Singleton accessor."""
    return SwarmEvolutionEngine()
