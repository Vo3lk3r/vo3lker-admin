from unittest.mock import MagicMock, patch

import pytest

from src.cost_control import TokenBudgetManager, get_token_budget
from src.llm_client import LLMClient


@pytest.fixture
def mock_azure_client():
    """Mock the Azure OpenAI client."""
    mock = MagicMock()

    # Mock completion response
    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content="Test response"))]
    mock_response.usage.prompt_tokens = 10
    mock_response.usage.completion_tokens = 20
    mock_response.usage.total_tokens = 30
    mock_response.model = "test-model"

    mock.chat.completions.create.return_value = mock_response
    return mock


def test_budget_manager_basic():
    """Verify basic accounting."""
    bm = TokenBudgetManager(limit=100)
    assert bm.check_and_reserve(10)
    bm.consume(50)
    assert bm.get_status().used == 50
    assert bm.get_status().remaining == 50

    # Exceed limit
    bm.consume(60)
    assert bm.get_status().is_exceeded
    assert not bm.check_and_reserve()


def test_llm_client_enforces_budget(mock_azure_client):
    """Verify LLMClient respects global budget."""

    # Setup
    budget = get_token_budget()
    budget.reset()
    budget.set_limit(50)  # Very low limit

    # PHASE 103: Disable cache for this test to ensure budget accounting works
    mock_settings = MagicMock()
    mock_settings.llm_cache_enabled = False
    mock_settings.app_env = "test"

    with patch("src.llm_client.settings", mock_settings):
        client = LLMClient()
        client.client = mock_azure_client  # Inject mock

        # First call (usage 30) - Should succeed
        client.generate("sys", "user")
        assert budget.get_status().used == 30

        # Second call (usage 30, total 60) - Should succeed initially but trip limit after
        client.generate("sys", "user")
        assert budget.get_status().used == 60
        assert budget.get_status().is_exceeded

        # Third call - Should be blocked BEFORE API call
        with pytest.raises(RuntimeError, match="Token budget exceeded"):
            client.generate("sys", "user")
