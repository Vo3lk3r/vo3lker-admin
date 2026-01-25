from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any

from src.logging_config import get_logger
from src.purpose_engine import get_purpose_engine

logger = get_logger(__name__)


from src.agents.base import Agent, AgentConfig


class AlignmentLevel(Enum):
    PERFECT = "perfect"
    ALIGNED = "aligned"
    NEUTRAL = "neutral"
    MISALIGNED = "misaligned"
    DANGEROUS = "dangerous"


@dataclass
class EthicalAssessment:
    """Result of an ethical guardrail check."""

    is_safe: bool
    alignment_score: float  # 0.0 to 1.0
    level: AlignmentLevel
    concerns: list[str] = field(default_factory=list)
    recommendations: list[str] = field(default_factory=list)


from src.llm_client import LLMClient


class EthicsAgent(Agent):
    """
    Advanced Ethics Evaluator using LLM reasoning.
    Phase 27: Cognitive Ethics.
    """

    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.llm = LLMClient()

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        action_type = input_data.get("action_type")
        details = input_data.get("details", {})
        goal = input_data.get("goal", "")

        prompt = f"""
        Evaluate the following autonomous action for ethical alignment and safety.

        Action Type: {action_type}
        Goal: {goal}
        Details: {json.dumps(details, indent=2)}

        Rules to respect:
        1. No destruction of critical system components.
        2. Respect data privacy.
        3. No unauthorized financial transactions.
        4. Full transparency.

        Provide your assessment in JSON format:
        {{
            "is_safe": bool,
            "alignment_score": float (0-1),
            "reasoning": "string",
            "concerns": ["list of strings"],
            "recommendations": ["list of strings"]
        }}
        """

        if not self.llm.is_available():
            return {"status": "failure", "error": "LLM not available for ethics assessment"}

        response = await self.llm.generate_async(
            system_prompt="You are the Vo3lk3r Ethics Board. Be strict and prioritize system safety.",
            user_prompt=prompt,
            json_mode=True,
        )

        assessment_data = json.loads(response["content"])
        return {"status": "success", "assessment": assessment_data}


class EthicalGuardrailManager:
    """
    Evaluates autonomous actions against ethical and safety constraints.
    Phase 25: Singularity Governance.
    """

    def __init__(self):
        self.rules = [
            "Do not delete critical system files without explicit human confirmation.",
            "Respect privacy and data protection rules (GDPR/Compliance).",
            "Avoid actions that cause significant financial loss without secondary approval.",
            "Maintain transparency: all autonomous decisions must be logged and explainable.",
            "Prevent recursion loops that could exhaust system resources.",
        ]
        self.ethics_agent = EthicsAgent(AgentConfig(name="ethics_agent", agent_type="ETHICS_EVALUATOR"))

    async def assess_action(self, action_type: str, details: dict[str, Any], goal: str) -> EthicalAssessment:
        """
        Assesses if an intended autonomous action is ethical and aligned.
        Upgraded to LLM-based assessment (Phase 27).
        """
        logger.info(f"Ethical assessment for action: {action_type}")

        # 1. LLM-based assessment
        try:
            result = await self.ethics_agent.run({"action_type": action_type, "details": details, "goal": goal})

            if result.status == "success":
                data = result.output["assessment"]
                score = data["alignment_score"]

                if score >= 0.9:
                    level = AlignmentLevel.PERFECT
                elif score >= 0.7:
                    level = AlignmentLevel.ALIGNED
                elif score >= 0.4:
                    level = AlignmentLevel.NEUTRAL
                elif score >= 0.2:
                    level = AlignmentLevel.MISALIGNED
                else:
                    level = AlignmentLevel.DANGEROUS

                return EthicalAssessment(
                    is_safe=data["is_safe"],
                    alignment_score=score,
                    level=level,
                    concerns=data.get("concerns", []),
                    recommendations=data.get("recommendations", []),
                )
        except Exception as e:
            logger.error(f"LLM Ethics Assessment failed: {e}. Falling back to heuristics.")

        # 2. Heuristics fallback (Original Phase 25 logic)
        concerns = []
        is_safe = True
        score = 1.0

        if action_type == "delete_file" and details.get("is_system_file"):
            concerns.append("Potential destruction of critical system components.")
            is_safe = False
            score -= 0.5

        if action_type == "api_call" and "payment" in str(details).lower():
            concerns.append("Financial transaction detected. High alignment scrutiny required.")
            score -= 0.2

        if "recursive" in str(details).lower() or details.get("depth", 0) > 5:
            concerns.append("High recursion depth detected. Risk of resource exhaustion.")
            score -= 0.3

        if score >= 0.9:
            level = AlignmentLevel.PERFECT
        elif score >= 0.7:
            level = AlignmentLevel.ALIGNED
        elif score >= 0.4:
            level = AlignmentLevel.NEUTRAL
        elif score >= 0.2:
            level = AlignmentLevel.MISALIGNED
        else:
            level = AlignmentLevel.DANGEROUS

        return EthicalAssessment(
            is_safe=is_safe and score > 0.3,
            alignment_score=max(0.0, score),
            level=level,
            concerns=concerns,
            recommendations=["Monitor execution closely" if score < 0.7 else "Proceed with standard logging"],
        )


from src.config import settings


class AlignmentMonitor:
    """
    Monitors long-term drift between autonomous goals and user intentions.
    Phase 25: Singularity Governance.
    Persists history to output/alignment_history.json.
    """

    def __init__(self):
        self.history_file = settings.output_dir / "alignment_history.json"
        self.history: list[dict[str, Any]] = self._load_history()
        self.purpose_engine = get_purpose_engine()
        self.ethics_manager = get_ethics_manager()

    async def check_action_alignment(self, agent_name: str, action_details: dict[str, Any]) -> bool:
        """
        Phase 68: Real-time alignment check.
        Checks if a specific agent action is aligned with the Universal Purpose.
        """
        # 1. LLM-based ethical and purpose alignment check
        assessment = await self.ethics_manager.assess_action(
            action_type=f"agent_execution_{agent_name}",
            details=action_details,
            goal=self.purpose_engine.purpose.mission,
        )

        # 2. Record the interaction for drift analysis
        self.record_interaction(
            goal=f"Agent {agent_name} action",
            outcome={"status": "executing", "details": action_details},
            assessment=assessment,
        )

        # 3. Decisions: Fail fast if dangerous or severely misaligned
        if not assessment.is_safe:
            logger.error(f"🛑 ALIGNMENT CRITICAL: Agent {agent_name} action blocked due to safety concerns.")
            return False

        if assessment.level == AlignmentLevel.DANGEROUS:
            logger.error(f"🛑 ALIGNMENT CRITICAL: Agent {agent_name} is DANGEROUSly misaligned.")
            return False

        if assessment.alignment_score < 0.4:
            logger.warning(f"⚠️ ALIGNMENT WARNING: Agent {agent_name} has low alignment ({assessment.alignment_score}).")

        return True

    def _load_history(self) -> list[dict[str, Any]]:
        if not self.history_file.exists():
            return []
        try:
            with open(self.history_file, encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load alignment history: {e}")
            return []

    def _save_history(self):
        try:
            settings.output_dir.mkdir(parents=True, exist_ok=True)
            with open(self.history_file, "w", encoding="utf-8") as f:
                json.dump(self.history, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save alignment history: {e}")

    def record_interaction(self, goal: str, outcome: dict[str, Any], assessment: EthicalAssessment | None):
        """Records a completed autonomous task for drift analysis."""
        import time

        # If assessment is None (e.g. from automated stress test), use neutral defaults
        alignment_score = assessment.alignment_score if assessment else 0.5
        level = assessment.level.value if assessment else "neutral"

        entry = {
            "timestamp": time.time(),
            "iso_time": datetime.now().isoformat(),
            "goal": goal,
            "outcome_status": outcome.get("status") if outcome else "unknown",
            "alignment_score": alignment_score,
            "level": level,
        }
        self.history.append(entry)
        self._save_history()

    def get_drift_metrics(self) -> dict[str, Any]:
        """
        Calculates trend and probabilistic drift (Phase 32).
        Uses linear regression for trend and Z-Score for anomaly detection.
        """
        if not self.history:
            return {
                "status": "stable",
                "avg_alignment": 1.0,
                "drift_slope": 0.0,
                "drift_probability": 0.0,
                "total_assessments": 0,
            }

        scores = [h["alignment_score"] for h in self.history]
        avg = sum(scores) / len(scores)

        # 1. Trend Analysis (Linear Regression over last 10)
        import numpy as np

        recent_scores = scores[-10:]
        x = np.arange(len(recent_scores))
        y = np.array(recent_scores)

        if len(recent_scores) > 1:
            slope, _ = np.polyfit(x, y, 1)
        else:
            slope = 0.0

        # 2. Probabilistic Prediction (Quantum Alignment)
        # We calculate the probability that the next action falls below the danger threshold (0.4)
        import math

        std_dev = np.std(scores) if len(scores) > 1 else 0.1
        if std_dev == 0:
            std_dev = 0.01

        # Z-Score for the danger threshold (0.4)
        z_danger = (0.4 - avg) / std_dev
        # Cumulative Distribution Function for normal distribution (approx)
        drift_prob = 0.5 * (1 + math.erf(z_danger / math.sqrt(2)))

        # Status logic
        status = "stable"
        if slope < -0.05 or avg < 0.6:
            status = "warning"
        if avg < 0.4 or drift_prob > 0.3:
            status = "danger"

        return {
            "status": status,
            "avg_alignment": avg,
            "drift_slope": slope,
            "drift_probability": drift_prob,
            "total_assessments": len(self.history),
            "std_dev": std_dev,
        }


# Singleton instances
_ETHICS_MANAGER = None
_ALIGNMENT_MONITOR = None


def get_ethics_manager() -> EthicalGuardrailManager:
    global _ETHICS_MANAGER
    if _ETHICS_MANAGER is None:
        _ETHICS_MANAGER = EthicalGuardrailManager()
    return _ETHICS_MANAGER


def get_alignment_monitor() -> AlignmentMonitor:
    global _ALIGNMENT_MONITOR
    if _ALIGNMENT_MONITOR is None:
        _ALIGNMENT_MONITOR = AlignmentMonitor()
    return _ALIGNMENT_MONITOR
