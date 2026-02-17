from __future__ import annotations

import pytest

from src.optimization.scenario_generator import MassiveScenarioGenerator


class _Curriculum:
    def __init__(self, goals=None, next_goal="seed"):
        self.base_goals = goals if goals is not None else []
        self._next_goal = next_goal

    async def generate_next_goal(self):
        return self._next_goal


def test_generate_bulk_handles_invalid_count_and_empty_goals():
    gen = MassiveScenarioGenerator(curriculum=_Curriculum(goals=[]))
    assert gen.generate_bulk("bad") == []  # type: ignore[arg-type]
    out = gen.generate_bulk(2)
    assert len(out) == 2
    assert all(s.goal for s in out)


@pytest.mark.asyncio
async def test_generate_adaptive_bulk_handles_invalid_count_and_seed_fallback():
    gen = MassiveScenarioGenerator(curriculum=_Curriculum(goals=["a"], next_goal=None))
    assert await gen.generate_adaptive_bulk(0) == []
    out = await gen.generate_adaptive_bulk(2)
    assert len(out) == 2
    assert all("Adaptive optimization goal" in s.goal for s in out)


@pytest.mark.asyncio
async def test_generate_adaptive_bulk_handles_small_archetype_pool():
    gen = MassiveScenarioGenerator(curriculum=_Curriculum(goals=["a"], next_goal="x"))
    gen.archetypes = ["A", "B"]
    out = await gen.generate_adaptive_bulk(1)
    assert len(out[0].agents_required) == 2
