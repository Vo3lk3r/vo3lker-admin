from unittest.mock import MagicMock

import pytest

from src.eval.evaluators.compliance import ComplianceEvaluator
from src.eval.evaluators.tone import ToneEvaluator


@pytest.mark.asyncio
async def test_compliance_evaluator():
    evaluator = ComplianceEvaluator()

    # Success case
    res = await evaluator.evaluate("This product contains peanuts.", context={"must_contain": ["peanuts"]})
    assert res.score == 1.0

    # Failure case
    res = await evaluator.evaluate("This product is safe.", context={"must_contain": ["peanuts"]})
    assert res.score < 1.0
    assert "Missing required phrase" in res.metadata["failures"][0]


@pytest.mark.asyncio
async def test_tone_evaluator():
    mock_llm = MagicMock()
    mock_llm.generate.return_value = {"content": '{"score": 0.9, "reason": "Very professional"}'}

    evaluator = ToneEvaluator(llm_client=mock_llm)
    res = await evaluator.evaluate("Dear Sir...", context={"target_tone": "formal"})

    assert res.score == 0.9
    assert res.reason == "Very professional"
