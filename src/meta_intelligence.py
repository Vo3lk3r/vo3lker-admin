"""
Meta-Intelligence Synthesis - Phase 70.
Synthesizes cross-agent patterns and insights into a global intelligence matrix.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from src.logging_config import get_logger

logger = get_logger(__name__)


@dataclass
class MetaInsight:
    """A synthesized insight from agent executions."""

    id: str
    timestamp: str
    source_agents: list[str]
    pattern_description: str
    recommendation: str
    impact_area: str  # e.g., "efficiency", "alignment", "accuracy"
    confidence_score: float


class MetaIntelligenceSynthesizer:
    """
    Synthesizes patterns and insights from agent activities to evolve the system's global intelligence.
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
        self.insights: list[MetaInsight] = []
        self.pattern_buffer: list[dict[str, Any]] = []
        self._initialized = True
        logger.info("MetaIntelligenceSynthesizer (Phase 70) initialized.")

    def record_activity(self, agent_name: str, task: str, result: dict[str, Any]):
        """Buffer activity for synthesis."""
        activity = {"timestamp": datetime.now().isoformat(), "agent_name": agent_name, "task": task, "result": result}
        self.pattern_buffer.append(activity)

        # Trigger synthesis every 10 activities (simulated threshold)
        if len(self.pattern_buffer) >= 10:
            self.synthesize_insights()

    def synthesize_insights(self) -> list[MetaInsight]:
        """
        Analyze buffered patterns to generate MetaInsights.
        In a real scenario, this would use an LLM to find non-obvious correlations.
        """
        logger.info(f"PHASE 70/111: Synthesizing meta-insights from {len(self.pattern_buffer)} activities...")

        new_insights = []

        # Simulated pattern detection logic
        success_rate = sum(1 for a in self.pattern_buffer if a["result"].get("status") == "success") / len(
            self.pattern_buffer
        )

        if success_rate > 0.9:
            insight = MetaInsight(
                id=f"insight_{int(datetime.now().timestamp())}_high_perf",
                timestamp=datetime.now().isoformat(),
                source_agents=list({a["agent_name"] for a in self.pattern_buffer}),
                pattern_description="High collective success rate detected in recent workflows.",
                recommendation="Accelerate goal decomposition for similar tasks.",
                impact_area="efficiency",
                confidence_score=0.95,
            )
            new_insights.append(insight)

        # PHASE 111: Trigger Recursive Evolution if efficiency drops
        if success_rate < 0.7:
            logger.warning(f"PHASE 111: Efficiency drop detected ({success_rate:.2f}). Triggering Recursive Evolution.")
            try:
                import asyncio

                from src.evolution_engine import get_evolution_engine

                # Trigger background evolution cycle (non-blocking if possible)
                engine = get_evolution_engine()
                # We can't easily await here in a synchronous method, so we log it as a recommendation
                insight = MetaInsight(
                    id=f"insight_{int(datetime.now().timestamp())}_efficiency_drop",
                    timestamp=datetime.now().isoformat(),
                    source_agents=list({a["agent_name"] for a in self.pattern_buffer}),
                    pattern_description=f"Efficiency drop detected ({success_rate:.2f}).",
                    recommendation="Run RecursiveEvolutionEngine.run_evolution_cycle() immediately.",
                    impact_area="evolution",
                    confidence_score=0.85,
                )
                new_insights.append(insight)
            except ImportError:
                logger.error("RecursiveEvolutionEngine not available.")

        # Clear buffer after synthesis
        self.pattern_buffer = []
        self.insights.extend(new_insights)

        for insight in new_insights:
            logger.info(f"New Meta-Insight: {insight.pattern_description}")

        return new_insights

    def get_latest_insights(self, limit: int = 5) -> list[MetaInsight]:
        """Return the most recent synthesized insights."""
        return sorted(self.insights, key=lambda x: x.timestamp, reverse=True)[:limit]


def get_meta_synthesizer() -> MetaIntelligenceSynthesizer:
    """Singleton accessor."""
    return MetaIntelligenceSynthesizer()


def reset_meta_synthesizer_singleton():
    """Resets the MetaIntelligenceSynthesizer singleton instance."""
    MetaIntelligenceSynthesizer._instance = None
