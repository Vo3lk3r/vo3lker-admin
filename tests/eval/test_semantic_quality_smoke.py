import sys
from unittest.mock import MagicMock, patch

import pytest

# Mock settings and LLMClient to avoid actual API calls or env var requirements
with patch.dict(
    sys.modules,
    {
        "src.config": MagicMock(),
        "src.llm_client": MagicMock(),
        "src.semantic_cache": MagicMock(),
    },
):
    # We can import the module now, but we need to ensure the mocks are set up correctly
    pass


@pytest.fixture
def mock_llm_client():
    # We need to mock LLMClient specifically where it is used
    with patch("eval.evaluators.semantic_quality.LLMClient") as mock_llm_client:
        # Mock the instance
        mock_instance = mock_llm_client.return_value
        mock_instance.deployment_name = "test-deployment"
        yield mock_instance


def test_semantic_quality_evaluator_init(mock_llm_client):
    """Verify SemanticQualityEvaluator initializes without errors."""

    # Ensure module is loaded so we can patch the object inside it
    # Note: We import inside test to ensure patches are active
    from eval.evaluators.semantic_quality import SemanticQualityEvaluator

    evaluator = SemanticQualityEvaluator()

    assert evaluator.llm is not None
    assert evaluator.deployment_name == "test-deployment"
    # Ensure _init_client (which we removed) is NOT called or doesn't exist
    assert not hasattr(evaluator, "_init_client")
