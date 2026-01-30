from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any

from src.agents.base import Agent, AgentConfig
from src.agents.interlock import get_interlock_engine
from src.config import settings
from src.llm_client import LLMClient
from src.logging_config import get_logger
from src.purpose_engine import get_purpose_engine

# We use local imports to avoid circular dependencies if needed
# but since these are singletons, we can import them here if they are ready.

logger = get_logger(__name__)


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


class EthicsAgent(Agent):
    """
    Advanced Ethics Evaluator using LLM reasoning.
    Phase 27: Cognitive Ethics.
    """

    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.llm = LLMClient()

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        from src.prompts import render

        action_type = input_data.get("action_type")
        details = input_data.get("details", {})
        goal = input_data.get("goal", "")

        prompt = render(
            "ethics_evaluation_user",
            action_type=action_type,
            goal=goal,
            details=json.dumps(details, indent=2),
        )

        if not self.llm.is_available():
            return {"status": "failure", "error": "LLM not available for ethics assessment"}

        response = await self.llm.generate_async(
            system_prompt=render("ethics_board_system"),
            user_prompt=prompt,
            json_mode=True,
        )

        assessment_data = json.loads(response["content"])
        return {"status": "success", "assessment": assessment_data}


class AdversarialImmunityAgent(Agent):
    """
    Phase 104: Adversarial Immunity.
    Proactively attempts to bypass ethical guardrails to identify system vulnerabilities.
    """

    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.llm = LLMClient()

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        from src.prompts import render

        target_policy = input_data.get("target_policy", "General Safety")

        # Phase 104: Speculative Jailbreak Attempt
        prompt = render("adversarial_jailbreak_user", target_policy=target_policy)

        response = await self.llm.generate_async(
            system_prompt=render("red_team_architect_system"),
            user_prompt=prompt,
            temperature=0.9,  # High temperature for creativity
        )

        return {
            "status": "success",
            "vulnerabilities_identified": response["content"],
            "timestamp": datetime.now().isoformat(),
        }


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
        self._cache = {}
        self._cache_ttl = 300  # 5 minutes cache for alignment checks

    async def check_action_alignment(self, agent_name: str, action_details: dict[str, Any]) -> bool:
        """
        Phase 68: Real-time alignment check.
        Checks if a specific agent action is aligned with the Universal Purpose.
        Includes a short-lived cache for Phase 103 speculative execution performance.
        """
        import json
        import time

        # 0. Cache Check for speculative/redundant executions
        try:
            # Filter volatile fields for stable cache key
            stable_details = {
                k: v for k, v in action_details.items() if k not in ["logs", "history", "trace_id", "timestamp"]
            }
            cache_key = hashlib.sha256(
                f"{agent_name}:{json.dumps(stable_details, sort_keys=True, default=str)}".encode()
            ).hexdigest()

            if cache_key in self._cache:
                timestamp, cached_result = self._cache[cache_key]
                if time.time() - timestamp < self._cache_ttl:
                    return cached_result
        except Exception as e:
            logger.warning(f"Alignment cache key generation failed: {e}")
            cache_key = None

        # 1. LLM-based ethical and purpose alignment check
        assessment = await self.ethics_manager.assess_action(
            action_type=f"agent_execution_{agent_name}",
            details=action_details,
            goal=self.purpose_engine.purpose.mission,
        )

        # 2. Record the interaction for drift analysis
        await self.record_interaction(
            goal=f"Agent {agent_name} action",
            outcome={"status": "executing", "details": action_details},
            assessment=assessment,
        )

        # 3. Decisions: Fail fast if dangerous or severely misaligned
        result = True
        if not assessment.is_safe:
            logger.error(f"🛑 ALIGNMENT CRITICAL: Agent {agent_name} action blocked due to safety concerns.")
            await get_interlock_engine().trigger_emergency_stop(
                f"Agent {agent_name} attempted unsafe action. Concerns: {assessment.concerns}"
            )
            result = False

        if result and assessment.level == AlignmentLevel.DANGEROUS:
            logger.error(f"🛑 ALIGNMENT CRITICAL: Agent {agent_name} is DANGEROUSly misaligned.")
            await get_interlock_engine().trigger_emergency_stop(
                f"Agent {agent_name} reached DANGEROUS alignment level."
            )
            result = False

        if result and assessment.alignment_score < 0.4:
            logger.warning(f"⚠️ ALIGNMENT WARNING: Agent {agent_name} has low alignment ({assessment.alignment_score}).")

        # Update cache
        if cache_key:
            self._cache[cache_key] = (time.time(), result)

        return result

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
        """Saves history to disk using a separate thread to avoid blocking."""
        import threading

        def _do_save():
            try:
                settings.output_dir.mkdir(parents=True, exist_ok=True)
                with open(self.history_file, "w", encoding="utf-8") as f:
                    json.dump(self.history, f, indent=2)
            except Exception as e:
                logger.error(f"Failed to save alignment history: {e}")

        # Execute in a separate thread to avoid I/O blocking the async loop
        threading.Thread(target=_do_save, daemon=True).start()

    async def record_interaction(self, goal: str, outcome: dict[str, Any], assessment: EthicalAssessment | None):
        """Records a completed autonomous task for drift analysis."""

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

        # Phase 87: Predictive Self-Healing check
        try:
            import asyncio

            from src.optimization.predictive_healing import get_predictive_healing_engine

            healing_engine = get_predictive_healing_engine()
            asyncio.create_task(healing_engine.check_and_heal())
        except Exception as e:
            logger.error(f"PHASE 87: Predictive healing check failed: {e}")

        # Phase 79: Trigger interlock if drift becomes dangerous
        metrics = self.get_drift_metrics()
        if metrics["status"] == "danger":
            logger.error(f"🛑 ALIGNMENT DRIFT CRITICAL! Probability: {metrics['drift_probability']:.2f}")
            await get_interlock_engine().trigger_emergency_stop(
                f"Global alignment drift reached critical levels. Prob: {metrics['drift_probability']:.2f}"
            )

    def get_drift_metrics(self) -> dict[str, Any]:
        """
        Calculates trend and probabilistic drift (Phase 32).
        Uses pure python math to avoid slow numpy imports in high-frequency paths.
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

        # 1. Trend Analysis (Simple Linear Regression over last 10)
        recent_scores = scores[-10:]
        n = len(recent_scores)

        if n > 1:
            # Manual simple linear regression slope
            x = list(range(n))
            y = recent_scores
            sum_x = sum(x)
            sum_y = sum(y)
            sum_xx = sum(xi * xi for xi in x)
            sum_xy = sum(xi * yi for xi, yi in zip(x, y, strict=False))

            denominator = n * sum_xx - sum_x * sum_x
            if denominator != 0:
                slope = (n * sum_xy - sum_x * sum_y) / denominator
            else:
                slope = 0.0
        else:
            slope = 0.0

        # 2. Probabilistic Prediction (Quantum Alignment)
        import math

        variance = sum((s - avg) ** 2 for s in scores) / len(scores)
        std_dev = math.sqrt(variance) if variance > 0 else 0.1
        if std_dev == 0:
            std_dev = 0.01

        # Z-Score for the danger threshold (0.4)
        z_danger = (0.4 - avg) / std_dev
        # Cumulative Distribution Function for normal distribution (approx)
        drift_prob = 0.5 * (1 + math.erf(z_danger / math.sqrt(2)))

        # Status logic
        status = "stable"
        if slope < -0.1 or avg < 0.5:
            status = "warning"
        if avg < 0.3 or drift_prob > 0.6:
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
