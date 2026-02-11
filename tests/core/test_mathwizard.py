from __future__ import annotations

import pytest

from src.tools.autonomous.mathwizard import MathWizard


@pytest.mark.asyncio
async def test_mathwizard_adds_numbers():
    tool = MathWizard()
    assert await tool.execute(a=2, b=3) == 5.0


@pytest.mark.asyncio
async def test_mathwizard_multiply_and_coerce_invalid():
    tool = MathWizard()
    assert await tool.execute(a="2", b="4", multiply=True) == 8.0
    assert await tool.execute(a="bad", b=5) == 5.0
