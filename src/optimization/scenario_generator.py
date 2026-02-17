import logging
import random

from src.optimization.adaptive_curriculum import AdaptiveCurriculumEngine
from src.optimization.virtual_space import Scenario

logger = logging.getLogger("ScenarioGenerator")


class MassiveScenarioGenerator:
    """
    Generates high volumes of training scenarios for the Virtual Space.
    """

    def __init__(self, curriculum: AdaptiveCurriculumEngine):
        self.curriculum = curriculum
        self.archetypes = [
            "Neural_Architect",
            "Security_Sentinel",
            "Economic_Strategist",
            "Ethics_Guardian",
            "Swarm_Orchestrator",
            "Memory_Curator",
            "Chaos_Engineer",
            "Protocol_Enforcer",
            "Data_Synthesizer",
        ]

    def generate_bulk(self, count: int) -> list[Scenario]:
        """
        Generates 'count' scenarios by permuting base goals and randomizing parameters.
        """
        try:
            count = int(count)
        except (TypeError, ValueError):
            count = 0
        if count <= 0:
            return []

        scenarios = []
        base_goals = [str(g) for g in getattr(self.curriculum, "base_goals", []) if str(g).strip()]
        if not base_goals:
            base_goals = ["Improve system robustness under constrained resources."]

        for i in range(count):
            base_goal = random.choice(base_goals)
            complexity = random.uniform(0.1, 1.0)

            # Add some entropy to the goal
            goal_suffix = f" (Variation {random.randint(1000, 9999)} - Complexity {complexity:.2f})"
            goal = base_goal + goal_suffix

            # Randomize team composition
            team_size = random.randint(3, 12)
            team = random.sample(self.archetypes, min(team_size, len(self.archetypes)))

            scenarios.append(
                Scenario(
                    id=f"mass_gen_{i}_{int(random.random() * 100000)}",
                    goal=goal,
                    complexity=complexity,
                    constraints=["resource_limit", "strict_governance"] if complexity > 0.7 else [],
                    agents_required=team,
                    chaos_intensity=random.uniform(0.0, 0.5) if i % 10 == 0 else 0.1,
                )
            )

        return scenarios

    async def generate_adaptive_bulk(self, count: int) -> list[Scenario]:
        """
        Uses the curriculum engine to generate a seed goal, then expands it.
        """
        try:
            count = int(count)
        except (TypeError, ValueError):
            count = 0
        if count <= 0:
            return []

        seed_goal_raw = await self.curriculum.generate_next_goal()
        seed_goal = str(seed_goal_raw or "Adaptive optimization goal")
        scenarios = []

        for i in range(count):
            complexity = random.uniform(0.3, 0.9)
            scenarios.append(
                Scenario(
                    id=f"adaptive_gen_{i}",
                    goal=f"{seed_goal} - Iteration {i}",
                    complexity=complexity,
                    constraints=["adaptive_curriculum"],
                    agents_required=random.sample(self.archetypes, min(4, len(self.archetypes))),
                    chaos_intensity=0.2,
                )
            )
        return scenarios
