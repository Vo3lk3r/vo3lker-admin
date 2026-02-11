from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

from src.agents.hot_swap_engine import get_hot_swap_engine
from src.agents.tool_synthesizer import ToolSynthesizer


@pytest.mark.asyncio
async def test_phase_114_dynamic_hot_swap():
    engine = get_hot_swap_engine()
    tool_path = Path("src/tools/autonomous/mathwizard.py")
    original_tool_code = tool_path.read_text(encoding="utf-8") if tool_path.exists() else None

    # Mock LLM for ToolSynthesizer
    mock_code_1 = """
```python
from typing import Any
class MathWizard:
    async def execute(self, **kwargs) -> Any:
        return kwargs.get('a', 0) + kwargs.get('b', 0)
```
"""
    mock_code_2 = """
```python
from typing import Any
class MathWizard:
    async def execute(self, **kwargs) -> Any:
        a = kwargs.get('a', 0)
        b = kwargs.get('b', 0)
        if kwargs.get('multiply'):
            return a * b
        return a + b
```
"""

    try:
        with patch("src.agents.tool_synthesizer.LLMClient") as mock_llm:
            instance = mock_llm.return_value
            instance.generate_async = AsyncMock(side_effect=[{"content": mock_code_1}, {"content": mock_code_2}])

            synthesizer = ToolSynthesizer()

            tool_name = "MathWizard"
            requirement = "Initial version"

            # 1. Synthesize initial version
            result = await synthesizer.synthesize_tool(tool_name, requirement)
            assert result["success"] is True

            # 2. Load and use initial version
            tool = synthesizer.load_tool(tool_name)
            assert tool is not None
            assert await tool.execute(a=5, b=3) == 8

            # 3. Fix
            new_result = await synthesizer.synthesize_tool(tool_name, "New version")
            assert new_result["success"] is True

            # 4. Hot-Swap
            swapped = engine.hot_swap_tool(tool_name.lower(), new_result["code"])
            assert swapped is True

            # 5. Verify
            new_tool = engine.get_tool_instance(tool_name.lower(), tool_name)
            assert new_tool is not None
            assert await new_tool.execute(a=5, b=3, multiply=True) == 15
            assert await new_tool.execute(a=5, b=3, multiply=False) == 8
    finally:
        if original_tool_code is not None:
            tool_path.write_text(original_tool_code, encoding="utf-8")
