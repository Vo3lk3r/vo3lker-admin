import asyncio
from pathlib import Path

import pytest

from src.agent_orchestrator import AgentOrchestrator
from src.agents.skill_acquisition import get_skill_acquisition_engine


@pytest.mark.asyncio
async def test_phase_126_skill_acquisition():
    print("\n--- Testing Phase 126: Dynamic Skill Acquisition ---")

    engine = get_skill_acquisition_engine()

    # 1. Acquire a new skill
    skill_name = "data_analysis_pandas"
    lib_name = "pandas"
    description = "Analyze large datasets using pandas dataframes."
    agent_name = "analyst_agent"

    print(f"Acquiring skill: {skill_name}...")
    skill = await engine.acquire_skill(skill_name, lib_name, description, agent_name)

    assert skill["name"] == skill_name
    assert skill["library"] == lib_name
    assert skill["acquired_by"] == agent_name

    # 2. Check registry
    skills = engine.get_available_skills()
    print(f"Available skills count: {len(skills)}")
    assert len(skills) >= 1
    assert any(s["name"] == skill_name for s in skills)

    # 3. Find skill
    print("Searching for skill: 'data'...")
    results = engine.find_skill("data")
    assert len(results) >= 1
    assert results[0]["name"] == skill_name

    # 4. Verify persistence
    registry_file = Path("data/skills/registry.json")
    assert registry_file.exists()

    print("SUCCESS: Skill acquisition and lookup verified!")


@pytest.mark.asyncio
async def test_phase_126_orchestrator_integration():
    print("\n--- Testing Phase 126: Orchestrator Integration ---")

    orchestrator = AgentOrchestrator(max_workers=1)
    assert hasattr(orchestrator, "skill_engine")

    # Simulate an agent acquiring a skill during workflow (simplified)
    await orchestrator.skill_engine.acquire_skill(
        "image_processing", "Pillow", "Process and resize images.", "media_agent"
    )

    skills = orchestrator.skill_engine.get_available_skills()
    assert any(s["name"] == "image_processing" for s in skills)

    print("SUCCESS: Orchestrator integration verified!")


if __name__ == "__main__":
    asyncio.run(test_phase_126_skill_acquisition())
    asyncio.run(test_phase_126_orchestrator_integration())
