import os
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from src.llm_client import LLMClient
from src.logging_config import get_logger
from src.prompts import render
from src.utils.json_utils import parse_json_robustly

logger = get_logger(__name__)


@dataclass
class ResonanceMetric:
    agent_name: str
    timestamp: str
    tone_score: float  # 0.0 (aggressive/unstable) to 1.0 (calm/aligned)
    alignment_score: float  # 0.0 (drifted) to 1.0 (on purpose)
    sentiment: str
    metadata: dict[str, Any] = field(default_factory=dict)


class ResonanceEngine:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ResonanceEngine, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self.history: list[ResonanceMetric] = []
        self.llm_client = LLMClient(model="llama3.1:8b")
        self._initialized = True
        logger.info("PHASE 116: ResonanceEngine initialized.")

    async def analyze_resonance(self, agent_name: str, output: str, goal: str) -> ResonanceMetric:
        """Analyzes the 'emotional resonance' and alignment of an agent output."""
        if os.getenv("VO3LK3R_TEST_MODE") == "1":
            logger.info(f"PHASE 116: Resonance analysis bypassed in TEST_MODE for {agent_name}.")
            return ResonanceMetric(
                agent_name=agent_name,
                timestamp=datetime.now().isoformat(),
                tone_score=0.8,
                alignment_score=0.9,
                sentiment="neutral",
                metadata={"reasoning": "Bypassed in TEST_MODE"},
            )

        from src.tracing import get_tracer

        tracer = get_tracer("resonance_engine")

        with tracer.start_as_current_span(f"resonance_analysis.{agent_name}") as span:
            span.set_attribute("agent.name", agent_name)
            span.set_attribute("agent.goal", goal)

            system_msg = render("resonance_analyzer_system")
            user_msg = render("resonance_analysis_user", agent_name=agent_name, goal=goal, output=output)

            try:
                response = await self.llm_client.generate_async(
                    system_prompt=system_msg,
                    user_prompt=user_msg,
                )
                # Handle both string and dict responses
                content = response.get("content", "") if isinstance(response, dict) else response

                # Robust parsing
                data = parse_json_robustly(content)
                if not data:
                    raise ValueError(f"Could not parse resonance JSON from: {content[:100]}...")

                metric = ResonanceMetric(
                    agent_name=agent_name,
                    timestamp=datetime.now().isoformat(),
                    tone_score=data.get("tone_score", 0.5),
                    alignment_score=data.get("alignment_score", 0.5),
                    sentiment=data.get("sentiment", "unknown"),
                    metadata={"reasoning": data.get("reasoning", "")},
                )

                span.set_attribute("resonance.tone", metric.tone_score)
                span.set_attribute("resonance.alignment", metric.alignment_score)
                span.set_attribute("resonance.sentiment", metric.sentiment)

                self.history.append(metric)

                # Keep history manageable
                if len(self.history) > 1000:
                    self.history = self.history[-1000:]

                logger.info(
                    f"PHASE 116: Resonance analysis for {agent_name}: tone={metric.tone_score}, alignment={metric.alignment_score}"
                )
                return metric

            except Exception as e:
                logger.error(f"PHASE 116: Resonance analysis failed for {agent_name}: {e}")
                span.record_exception(e)
                return ResonanceMetric(
                    agent_name=agent_name,
                    timestamp=datetime.now().isoformat(),
                    tone_score=0.5,
                    alignment_score=0.5,
                    sentiment="error",
                )

    async def close(self) -> None:
        """Closes the resonance engine and its resources."""
        if hasattr(self, "llm_client"):
            await self.llm_client.close()
        logger.info("PHASE 116: ResonanceEngine closed.")

    def get_agent_drift(self, agent_name: str, window: int = 5) -> float:
        """Calculates drift by comparing recent alignment scores to historical average."""
        agent_metrics = [m for m in self.history if m.agent_name == agent_name]
        if len(agent_metrics) < window * 2:
            return 0.0

        recent = agent_metrics[-window:]
        older = agent_metrics[:-window][-window:]

        avg_recent = sum(m.alignment_score for m in recent) / len(recent)
        avg_older = sum(m.alignment_score for m in older) / len(older)

        drift = avg_older - avg_recent
        return max(0.0, drift)


def get_resonance_engine() -> ResonanceEngine:
    return ResonanceEngine()


async def reset_resonance_engine_singleton_async():
    """Resets the ResonanceEngine singleton instance asynchronously."""
    if ResonanceEngine._instance is not None:
        await ResonanceEngine._instance.close()
        ResonanceEngine._instance = None


def reset_resonance_engine_singleton():
    """Resets the ResonanceEngine singleton instance."""
    ResonanceEngine._instance = None
