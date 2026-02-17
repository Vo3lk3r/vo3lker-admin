"""
Phase 118: Agent Persona Evolution & Style Optimization.
Analyzes agent performance and resonance to optimize their personas/prompts.
"""

from datetime import datetime

from src.governance.emotional_resonance import get_resonance_engine
from src.governance.eval_mesh import get_eval_mesh
from src.llm_client import LLMClient
from src.logging_config import get_logger
from src.prompts import render

logger = get_logger(__name__)


class PersonaOptimizer:
    """
    Autonomous engine for evolving agent personas based on performance, resonance, and style.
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
        self.llm_client = LLMClient(model="llama3.1:8b")
        self.resonance_engine = get_resonance_engine()
        self.eval_mesh = get_eval_mesh()
        self.evolution_history: dict[str, list[dict]] = {}
        self._initialized = True
        logger.info("PHASE 118: Advanced PersonaOptimizer initialized.")

    async def optimize_persona(
        self, agent_name: str, current_prompt: str, goal: str, target_style: str = "professional"
    ) -> str | None:
        """
        Suggests an optimized prompt/persona based on resonance metrics and eval mesh data.
        """
        # 1. Gather Resonance Metrics
        history = getattr(self.resonance_engine, "history", [])
        if not isinstance(history, list):
            history = []
        res_metrics = [m for m in history if getattr(m, "agent_name", None) == agent_name]

        tone_values = [self._to_float(getattr(m, "tone_score", 0.7), default=0.7) for m in res_metrics]
        align_values = [self._to_float(getattr(m, "alignment_score", 0.7), default=0.7) for m in res_metrics]
        avg_tone = sum(tone_values) / len(tone_values) if tone_values else 0.7
        avg_align = sum(align_values) / len(align_values) if align_values else 0.7

        # 2. Gather Eval Mesh Stats
        eval_stats = self.eval_mesh.get_agent_reputation(agent_name)
        eval_stats = eval_stats if isinstance(eval_stats, dict) else {}
        avg_eval_score = self._to_float(eval_stats.get("avg_score", 0.0), default=0.0)

        # 3. Skip if performance is already excellent and we have few samples
        if avg_tone > 0.9 and avg_align > 0.9 and avg_eval_score > 0.9 and len(res_metrics) < 10:
            logger.info(f"PHASE 118: Performance for {agent_name} is excellent, skipping optimization.")
            return None

        logger.info(
            f"PHASE 118: Optimizing persona for {agent_name} (Tone: {avg_tone:.2f}, Align: {avg_align:.2f}, Eval: {avg_eval_score:.2f})"
        )

        recent_sentiments = (
            [str(getattr(m, "sentiment", "neutral")) for m in res_metrics[-5:]] if res_metrics else ["neutral"]
        )

        system_prompt = render("persona_optimizer_system")
        user_prompt = render(
            "persona_optimizer_user",
            agent_name=agent_name,
            goal=goal,
            current_prompt=str(current_prompt or ""),
            target_style=str(target_style or "professional"),
            avg_tone=avg_tone,
            avg_align=avg_align,
            avg_eval_score=avg_eval_score,
            recent_sentiments=", ".join(recent_sentiments),
        )

        try:
            response = await self.llm_client.generate_async(system_prompt=system_prompt, user_prompt=user_prompt)
            new_prompt_raw = response.get("content", "") if isinstance(response, dict) else response
            new_prompt = str(new_prompt_raw or "").strip()
            current_prompt_text = str(current_prompt or "")

            if new_prompt and new_prompt != current_prompt_text:
                if agent_name not in self.evolution_history or not isinstance(
                    self.evolution_history.get(agent_name), list
                ):
                    self.evolution_history[agent_name] = []

                self.evolution_history[agent_name].append(
                    {
                        "timestamp": datetime.now().isoformat(),
                        "old_prompt": current_prompt_text,
                        "new_prompt": new_prompt,
                        "metrics": {"tone": avg_tone, "align": avg_align, "eval": avg_eval_score},
                        "style": str(target_style or "professional"),
                    }
                )

                logger.info(
                    f"PHASE 118: Successfully generated optimized persona for {agent_name} in style '{target_style}'"
                )
                return new_prompt

            return None
        except Exception as e:
            logger.error(f"PHASE 118: Persona optimization failed for {agent_name}: {e}")
            return None

    @staticmethod
    def _to_float(value, default: float = 0.0) -> float:
        try:
            return float(value)
        except (TypeError, ValueError):
            return default


_optimizer = None


def get_persona_optimizer() -> PersonaOptimizer:
    global _optimizer
    if _optimizer is None:
        _optimizer = PersonaOptimizer()
    return _optimizer
