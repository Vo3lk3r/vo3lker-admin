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


@pytest.mark.asyncio
async def test_skill_fallback_does_not_overwrite_existing_tool(monkeypatch, tmp_path: Path):
    class _UnavailableLLM:
        def is_available(self) -> bool:
            return False

    class _FakeHotSwap:
        def __init__(self, tools_dir: Path):
            self.tools_dir = tools_dir

        def hot_swap_tool(self, tool_name: str, code: str) -> bool:
            target = self.tools_dir / f"{tool_name.lower()}.py"
            target.write_text(code, encoding="utf-8")
            return True

    tools_dir = tmp_path / "tools"
    tools_dir.mkdir(parents=True, exist_ok=True)
    target_tool = tools_dir / "pillow.py"
    original_code = (
        "class Pillow:\n" "    async def execute(self, **kwargs):\n" "        return {'status': 'specialized'}\n"
    )
    target_tool.write_text(original_code, encoding="utf-8")

    engine = get_skill_acquisition_engine()
    engine.llm = _UnavailableLLM()

    fake_hot_swap = _FakeHotSwap(tools_dir)
    monkeypatch.setattr("src.agents.hot_swap_engine.get_hot_swap_engine", lambda: fake_hot_swap)

    learned = await engine.learn_library("Pillow", "test_agent")
    assert learned["status"] == "active"
    assert learned["library"] == "Pillow"
    assert target_tool.read_text(encoding="utf-8") == original_code


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("library_name", "module_name", "original_code"),
    [
        (
            "requests",
            "requests",
            "class Requests:\n"
            "    async def execute(self, **kwargs):\n"
            "        return {'status': 'specialized_requests'}\n",
        ),
        (
            "scikit-learn",
            "scikit-learn",
            "class ScikitLearn:\n"
            "    async def execute(self, **kwargs):\n"
            "        return {'status': 'specialized_scikit'}\n"
            "\n"
            'globals()["scikit-learn"] = ScikitLearn\n',
        ),
    ],
)
async def test_skill_fallback_preserves_existing_tool_variants(
    monkeypatch, tmp_path: Path, library_name: str, module_name: str, original_code: str
):
    class _UnavailableLLM:
        def is_available(self) -> bool:
            return False

    class _FakeHotSwap:
        def __init__(self, tools_dir: Path):
            self.tools_dir = tools_dir

        def hot_swap_tool(self, tool_name: str, code: str) -> bool:
            target = self.tools_dir / f"{tool_name.lower()}.py"
            target.write_text(code, encoding="utf-8")
            return True

    tools_dir = tmp_path / "tools"
    tools_dir.mkdir(parents=True, exist_ok=True)
    target_tool = tools_dir / f"{module_name}.py"
    target_tool.write_text(original_code, encoding="utf-8")

    engine = get_skill_acquisition_engine()
    engine.llm = _UnavailableLLM()

    fake_hot_swap = _FakeHotSwap(tools_dir)
    monkeypatch.setattr("src.agents.hot_swap_engine.get_hot_swap_engine", lambda: fake_hot_swap)

    learned = await engine.learn_library(library_name, "test_agent")
    assert learned["status"] == "active"
    assert learned["library"] == library_name
    assert target_tool.read_text(encoding="utf-8") == original_code
