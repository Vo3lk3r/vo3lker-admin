import os
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.agents.autonomous_tool_manager import get_autonomous_tool_manager
from src.agents.hot_swap_engine import get_hot_swap_engine
from src.agents.tool_diagnosis import get_tool_diagnosis_agent
from src.agents.tool_synthesizer import get_tool_synthesizer


@pytest.fixture(autouse=True)
def clean_sys_modules():
    """Ensure sys.modules is clean for our test modules."""
    test_modules = ["failuretool", "reloadtesttool"]
    for mod in test_modules:
        if mod in sys.modules:
            del sys.modules[mod]
    yield
    for mod in test_modules:
        if mod in sys.modules:
            del sys.modules[mod]


@pytest.mark.asyncio
async def test_phase_114_tool_failure_recovery():
    """
    Test that a tool failure triggers diagnosis and self-healing.
    """
    manager = get_autonomous_tool_manager()
    synthesizer = get_tool_synthesizer()

    # Ensure directory exists
    os.makedirs("src/tools/autonomous", exist_ok=True)

    requirement = "A tool that fails initially but can be fixed."
    # The manager will generate a tool name based on the requirement hash.
    # From logs we know it is AutoTool_7cd5c7ac
    import hashlib

    h = hashlib.sha256(requirement.encode()).hexdigest()[:8]
    tool_name = f"AutoTool_{h}"

    # 1. Mock the first synthesis to return a tool that raises an exception
    broken_code = f"""
class {tool_name}:
    async def execute(self, **kwargs) -> str:
        raise ValueError("Simulated tool failure")
"""

    # 2. Mock the second (healed) synthesis to return a working tool
    working_code = f"""
class {tool_name}:
    async def execute(self, **kwargs) -> str:
        return "Healed and working!"
"""

    # Use patch.object on the instance to ensure it's applied
    with patch.object(synthesizer, "synthesize_tool", AsyncMock()) as mock_synth:
        # First call returns broken tool, second returns working tool
        mock_synth.side_effect = [
            {
                "success": True,
                "tool_name": tool_name,
                "code": broken_code,
                "file_path": f"src/tools/autonomous/{tool_name.lower()}.py",
            },
            {
                "success": True,
                "tool_name": tool_name,
                "code": working_code,
                "file_path": f"src/tools/autonomous/{tool_name.lower()}.py",
            },
        ]

        # Mock diagnosis agent to provide remediation
        diagnosis_agent = get_tool_diagnosis_agent()
        mock_diagnosis_output = {
            "status": "success",
            "output": {
                "llm_analysis": "The tool raises a ValueError. FIX: Remove the raise statement and return a success message.",
                "remediation": "Remove the raise statement and return a success message.",
            },
        }

        with patch.object(diagnosis_agent, "run", AsyncMock()) as mock_diag_run:
            mock_diag_run.return_value = MagicMock(status="success", output=mock_diagnosis_output["output"])

            # Request the tool - this will trigger the FIRST synthesis and hot-swap
            req_result = await manager.request_capability("test_agent", requirement)
            assert req_result["success"] is True
            tool_name = req_result["tool_name"]

            # Execute the tool (it should fail, trigger diagnosis, heal, and then succeed)
            result = await manager.run_tool(tool_name)

            assert result == "Healed and working!"
            assert mock_synth.call_count == 2
            assert "Diagnosis remediation" in mock_synth.call_args[0][1]


@pytest.mark.asyncio
async def test_phase_114_hot_reload_persistence():
    """
    Test that hot-swapped tools are correctly loaded and reloaded.
    """
    engine = get_hot_swap_engine()
    tool_name = "ReloadTestTool"
    tool_path = Path("src/tools/autonomous/ReloadTestTool.py")
    original_tool_code = tool_path.read_text(encoding="utf-8") if tool_path.exists() else None

    code_v1 = f"""
class {tool_name}:
    def __init__(self):
        self.version = 1
        # print("DEBUG: ReloadTestTool V1 initialized")
    async def execute(self, **kwargs):
        return self.version
"""

    code_v2 = f"""
class {tool_name}_v2:
    def __init__(self):
        self.version = 2
        # print("DEBUG: ReloadTestTool V2 initialized")
    async def execute(self, **kwargs):
        if kwargs.get("as_dict"):
            return {{"version": self.version, "request_id": str(kwargs.get("request_id", ""))}}
        return self.version
"""
    try:
        # 1. Load V1
        success = engine.hot_swap_tool(tool_name, code_v1)
        assert success is True

        instance1 = engine.get_tool_instance(tool_name, tool_name)
        assert instance1 is not None
        result1 = await instance1.execute()
        assert result1 == 1

        # 2. Load V2 (Hot Swap)
        success = engine.hot_swap_tool(tool_name, code_v2)
        assert success is True

        # We expect get_tool_instance to find the class case-insensitively or via suffix
        instance2 = engine.get_tool_instance(tool_name, f"{tool_name}_v2")
        assert instance2 is not None
        result2 = await instance2.execute()
        assert result2 == 2
    finally:
        if original_tool_code is not None:
            tool_path.write_text(original_tool_code, encoding="utf-8")
