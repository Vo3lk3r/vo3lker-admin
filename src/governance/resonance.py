"""
Phase 34: Cognitive Resonance Tuning.
Handles quality assessment and feedback loops for hybrid agents.
"""

import json
import logging
from dataclasses import asdict, dataclass
from pathlib import Path

from src.config import settings
from src.llm_client import LLMClient

logger = logging.getLogger(__name__)


@dataclass
class ResonanceResult:
    coherence: float  # 0.0 - 1.0: How well the output flows
    domain_alignment: float  # 0.0 - 1.0: How well it uses source agent expertise
    innovation: float  # 0.0 - 1.0: Value added beyond simple concatenation
    score: float  # Weighted average
    reason: str
    feedback: str


class ResonanceEvaluator:
    """
    Evaluates the "Resonance" of a hybrid agent's output.
    Ensures the synthesized persona is consistent and high-quality.
    """

    def __init__(self):
        self.llm = LLMClient()

    async def evaluate(self, hybrid_prompt: str, task: str, output: str) -> ResonanceResult:
        """
        Analyzes the output of a hybrid agent against its synthesized prompt and task.
        """
        eval_prompt = f"""
        SYSTEM: You are the Vo3lk3r Resonance Auditor.
        TASK: Evaluate the cognitive resonance of a hybrid agent's response.

        HYBRID PERSONA (System Prompt):
        {hybrid_prompt}

        TARGET TASK:
        {task}

        AGENT OUTPUT:
        {output}

        CRITERIA:
        1. Coherence (0-100): Does the response feel like it comes from a single unified persona?
        2. Domain Alignment (0-100): Does it effectively utilize the expertise defined in the hybrid persona?
        3. Innovation (0-100): Does it provide insights that a single agent wouldn't have provided (synergy)?

        Return JSON:
        {{
            "coherence": <int>,
            "domain_alignment": <int>,
            "innovation": <int>,
            "reason": "<short summary>",
            "feedback": "<improvement suggestions>"
        }}
        """

        try:
            if not self.llm.is_available():
                # Fallback to heuristic
                return self._fallback_eval(output)

            response = await self.llm.generate_async(
                system_prompt="You are the Vo3lk3r Resonance Auditor.", user_prompt=eval_prompt, json_mode=True
            )

            data = json.loads(response["content"])

            coherence = data.get("coherence", 50) / 100.0
            domain_alignment = data.get("domain_alignment", 50) / 100.0
            innovation = data.get("innovation", 50) / 100.0

            # Weighted Score: 40% Coherence, 40% Domain, 20% Innovation
            overall_score = (coherence * 0.4) + (domain_alignment * 0.4) + (innovation * 0.2)

            return ResonanceResult(
                coherence=coherence,
                domain_alignment=domain_alignment,
                innovation=innovation,
                score=overall_score,
                reason=data.get("reason", "No reason provided."),
                feedback=data.get("feedback", ""),
            )

        except Exception as e:
            logger.error(f"Resonance evaluation failed: {e}")
            return self._fallback_eval(output)

    def _fallback_eval(self, output: str) -> ResonanceResult:
        """Heuristic fallback when LLM is unavailable."""
        score = 0.5 if len(output) > 100 else 0.3
        return ResonanceResult(
            coherence=score,
            domain_alignment=score,
            innovation=0.1,
            score=score,
            reason="LLM unavailable. Heuristic fallback.",
            feedback="Enable LLM for detailed resonance tuning.",
        )


class FeedbackMesh:
    """
    Stores and retrieves successful synthesis patterns to improve future fusions.
    """

    def __init__(self, mesh_path: str | None = None):
        self.mesh_path = Path(mesh_path or settings.repo_root / "data" / "resonance_mesh.json")
        self.mesh_path.parent.mkdir(parents=True, exist_ok=True)
        self._load_mesh()

    def _load_mesh(self):
        if self.mesh_path.exists():
            try:
                with open(self.mesh_path, encoding="utf-8") as f:
                    self.patterns = json.load(f)
            except:
                self.patterns = []
        else:
            self.patterns = []

    def store_pattern(self, task: str, agent_ids: list[str], resonance: ResonanceResult):
        """Stores a successful pattern in the mesh."""
        pattern = {
            "task": task,
            "agent_ids": agent_ids,
            "resonance_score": resonance.score,
            "timestamp": settings.now_iso() if hasattr(settings, "now_iso") else "",
            "metrics": asdict(resonance),
        }
        self.patterns.append(pattern)

        # Keep only top 100 patterns or prune by score
        self.patterns = sorted(self.patterns, key=lambda x: x["resonance_score"], reverse=True)[:100]

        try:
            with open(self.mesh_path, "w", encoding="utf-8") as f:
                json.dump(self.patterns, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save feedback mesh: {e}")

    def suggest_agents(self, task: str) -> list[str] | None:
        """
        Suggests agent combinations based on similar tasks in the mesh.
        (Simplified version: returns agents from highest scoring similar task).
        """
        # Future: Implement semantic similarity search here
        if not self.patterns:
            return None
        return self.patterns[0]["agent_ids"]


_evaluator = None
_mesh = None


def get_resonance_evaluator() -> ResonanceEvaluator:
    global _evaluator
    if _evaluator is None:
        _evaluator = ResonanceEvaluator()
    return _evaluator


def get_feedback_mesh() -> FeedbackMesh:
    global _mesh
    if _mesh is None:
        _mesh = FeedbackMesh()
    return _mesh
