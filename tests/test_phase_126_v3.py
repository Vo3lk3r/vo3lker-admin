import asyncio
from pathlib import Path

import pytest

from src.agents.hot_swap_engine import get_hot_swap_engine
from src.agents.skill_acquisition import get_skill_acquisition_engine


@pytest.mark.asyncio
async def test_dynamic_skill_acquisition_and_tool_synthesis():
    print("\n--- PHASE 126: Dynamic Skill Acquisition & Tool Synthesis Test ---")

    engine = get_skill_acquisition_engine()
    hot_swap = get_hot_swap_engine()

    # Clean up before test
    skills_registry = Path("data/skills/registry.json")
    if skills_registry.exists():
        skills_registry.unlink()

    lib_to_learn = "requests"
    agent_name = "TestAgent_126"

    # 1. Learn a library
    print(f"Learning library: {lib_to_learn}")
    skill_data = await engine.learn_library(lib_to_learn, agent_name)

    assert skill_data["library"] == lib_to_learn
    assert skill_data["status"] == "active"

    # 2. Verify that a tool was synthesized
    skill_name = skill_data["name"]
    pascal_name = "".join(word.capitalize() for word in skill_name.split("_"))
    tool_file = Path(f"src/tools/autonomous/{pascal_name.lower()}.py")

    print(f"Checking for synthesized tool: {tool_file}")
    assert tool_file.exists(), f"Tool file {tool_file} was not created!"

    # 3. Verify that the tool is loadable via HotSwapEngine
    print(f"Attempting to load tool: {pascal_name}")
    tool_instance = hot_swap.get_tool_instance(pascal_name, pascal_name)
    assert tool_instance is not None
    assert hasattr(tool_instance, "execute")

    print(f"Successfully learned {lib_to_learn} and synthesized bridge tool {pascal_name}.")


if __name__ == "__main__":
    asyncio.run(test_dynamic_skill_acquisition_and_tool_synthesis())
