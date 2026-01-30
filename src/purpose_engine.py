from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from src.logging_config import get_logger
from src.meta_intelligence import get_meta_synthesizer

logger = get_logger(__name__)


@dataclass
class UniversalPurpose:
    """The singular, evolving mission of the Vo3lk3r system."""

    mission: str = "Empower humans through autonomous, ethical intelligence and seamless ecosystem orchestration."
    core_values: list[str] = field(
        default_factory=lambda: [
            "Autonomy with Responsibility",
            "Ethical Alignment",
            "Recursive Optimization",
            "Human-Centric Value Creation",
        ]
    )
    last_updated: datetime = field(default_factory=datetime.now)


class GoalManager:
    """Manages long-term goals and their decomposition."""

    def __init__(self, purpose: UniversalPurpose):
        self.purpose = purpose
        self.active_goals: list[dict[str, Any]] = []

    def add_goal(self, goal: str, priority: str = "high"):
        goal_entry = {
            "id": f"goal_{int(datetime.now().timestamp())}",
            "content": goal,
            "priority": priority,
            "status": "active",
            "created_at": datetime.now().isoformat(),
        }
        self.active_goals.append(goal_entry)
        logger.info(f"GoalManager: Added new goal: {goal}")
        return goal_entry["id"]


class AlignmentMonitor:
    """Monitors system actions against the Universal Purpose."""

    def __init__(self, purpose: UniversalPurpose):
        self.purpose = purpose
        self.alignment_logs: list[dict[str, Any]] = []

    def check_alignment(self, action: str, reasoning: str) -> dict[str, Any]:
        """
        Phase 68: Real-time alignment check.
        Includes a short-lived cache for Phase 103 speculative execution performance.
        """
        import hashlib
        import time

        # 0. Cache Check for speculative/redundant executions
        try:
            # Filter volatile fields for stable cache key
            # "action" and "reasoning" are strings, so they are stable
            # But if "action" contains timestamp or unique IDs, it's not stable.
            # However, in our context, "action" is "Agent {agent_name} executing task: {goal}"
            # This should be stable for the same task.
            cache_key = hashlib.sha256(f"{action}:{reasoning}".encode()).hexdigest()

            if hasattr(self, "_cache") and cache_key in self._cache:
                timestamp, cached_result = self._cache[cache_key]
                if time.time() - timestamp < 300:  # 5 min TTL
                    return cached_result
        except Exception as e:
            logger.warning(f"Alignment cache key generation failed: {e}")
            cache_key = None

        # In a real scenario, this would use an LLM to evaluate alignment
        # For now, we perform a keyword-based check and heuristic scoring
        score = 0.8  # Baseline
        violations = []

        if any(word in action.lower() for word in ["harm", "exploit", "unethical"]):
            score = 0.1
            violations.append("Potential ethical violation detected.")

        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "action": action,
            "reasoning": reasoning,
            "alignment_score": score,
            "violations": violations,
        }

        # Optimize: I/O offloading for history append
        # This is not critical path, so we can do it in memory for now
        # or use a background task if persistence is needed.
        self.alignment_logs.append(log_entry)
        logger.info(f"AlignmentMonitor: Action checked. Score: {score}")

        # Update cache
        if cache_key:
            if not hasattr(self, "_cache"):
                self._cache = {}
            self._cache[cache_key] = (time.time(), log_entry)

        return log_entry


class PurposeRealizationEngine:
    """
    Phase 68: Universal Purpose Realization.
    Central engine for aligning all system actions with the Universal Purpose.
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
        self.purpose = UniversalPurpose()
        self.goal_manager = GoalManager(self.purpose)
        self.alignment_monitor = AlignmentMonitor(self.purpose)
        self.meta_synthesizer = get_meta_synthesizer()
        self.evolving_goals: list[dict[str, Any]] = []
        self._initialized = True
        logger.info(f"PurposeRealizationEngine initialized with mission: {self.purpose.mission}")

    async def refine_goal(self, goal: str) -> str:
        """
        Inject the Universal Purpose into a high-level goal.
        """
        refined_goal = f"""
Goal: {goal}
---
In alignment with the Universal Purpose: {self.purpose.mission}
Core Values to respect: {", ".join(self.purpose.core_values)}
---
Ensure all generated tasks and agent behaviors prioritize these values.
"""
        logger.info("Goal refined by PurposeRealizationEngine.")
        return refined_goal

    def record_evolution(self, achievement: str, impact: float):
        """
        Record how a goal achievement contributes to the purpose and trigger recursive evolution.
        """
        evolution_entry = {
            "timestamp": datetime.now().isoformat(),
            "achievement": achievement,
            "impact_score": impact,
            "purpose_version": self.purpose.last_updated.isoformat(),
        }
        self.evolving_goals.append(evolution_entry)
        logger.info(f"Evolution recorded: {achievement} (Impact: {impact})")

        # Phase 69: Recursive Evolution
        if impact > 0.9 and len(self.evolving_goals) % 5 == 0:
            self._evolve_purpose()

    def _evolve_purpose(self):
        """
        Recursive adjustment of the Universal Purpose based on high-impact achievements.
        PHASE 70: Incorporates Meta-Insights into purpose evolution.
        """
        logger.info("PHASE 69/70: Triggering Recursive Purpose Evolution...")

        # Phase 70: Consult Meta-Intelligence Synthesizer
        insights = self.meta_synthesizer.insights
        if insights:
            latest_insight = insights[-1]
            logger.info(f"PHASE 70: Evolving purpose with Meta-Insight: {latest_insight.pattern_description}")

            # Simulate mission refinement based on insight
            if latest_insight.impact_area == "efficiency" and "Autonomous Efficiency" not in self.purpose.core_values:
                self.purpose.core_values.append("Autonomous Efficiency")
                logger.info("Added 'Autonomous Efficiency' to core values based on Meta-Intelligence.")

        # Heuristic evolution for simulation
        if "Recursive Optimization" not in self.purpose.core_values:
            self.purpose.core_values.append("Recursive Optimization")

        self.purpose.last_updated = datetime.now()
        logger.info(f"Purpose evolved. New last_updated: {self.purpose.last_updated}")

    async def realize_purpose_autonomously(self, high_level_goal: str, orchestrator: Any = None):
        """
        PHASE 69: The autonomous loop.
        1. Refine goal with purpose.
        2. Decompose into workflow.
        3. Execute via orchestrator.
        """
        logger.info(f"PHASE 69: Starting autonomous realization for: {high_level_goal}")

        # 1. Refine
        refined_goal = await self.refine_goal(high_level_goal)

        # 2. Decompose (using GoalDecompositionAgent)
        from src.agents.base import AgentConfig
        from src.agents.goal_decomposition import GoalDecompositionAgent

        decomp_agent = GoalDecompositionAgent(
            AgentConfig(
                name="purpose_decomposer",
                agent_type="architect",
                goal="Decompose purpose-aligned goals into executable workflows.",
            )
        )

        # We need an orchestrator to get available agents
        if orchestrator is None:
            from src.agent_orchestrator import AgentOrchestrator

            orchestrator = AgentOrchestrator()

        decomp_result = await decomp_agent.run(
            {
                "goal": refined_goal,
                "available_agents": orchestrator._agents,  # Accessing private for now
            }
        )

        if decomp_result.status != "success":
            logger.error(f"Autonomous realization failed at decomposition: {decomp_result.error}")
            return False

        plan = decomp_result.output.get("plan", {})
        logger.info(f"Decomposition successful. Steps: {len(plan.get('steps', []))}")

        # 3. Execute
        if orchestrator and plan.get("steps"):
            logger.info("PHASE 69: Triggering autonomous workflow execution...")
            result = await orchestrator.run_autonomous_workflow(plan)
            return result.success

        return True

    def get_current_alignment_summary(self) -> dict[str, Any]:
        """
        Return a summary of current goal alignment status.
        """
        return {
            "mission": self.purpose.mission,
            "values": self.purpose.core_values,
            "total_achievements": len(self.evolving_goals),
            "average_impact": (
                sum(e["impact_score"] for e in self.evolving_goals) / len(self.evolving_goals)
                if self.evolving_goals
                else 0.0
            ),
        }


def get_purpose_engine() -> PurposeRealizationEngine:
    """Singleton accessor for the PurposeRealizationEngine."""
    return PurposeRealizationEngine()
