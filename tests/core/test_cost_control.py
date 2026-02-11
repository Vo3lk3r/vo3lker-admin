import asyncio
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


@pytest.mark.asyncio
async def test_budget_manager_avoids_sync_deadlock_in_running_loop(monkeypatch):
    class _Backend:
        def __init__(self):
            self.calls = []

        def set_sync(self, key, value):
            self.calls.append((key, value))

    class _SharedState:
        def __init__(self):
            self.backend = _Backend()
            self.set_sync_called = False

        def set_sync(self, key, value):
            self.set_sync_called = True
            raise AssertionError("set_sync() should not be called from an active event loop")

        async def set(self, key, value, agent_name="unknown"):
            raise AssertionError("set() fallback should not be used when backend.set_sync exists")

    fake_sm = _SharedState()
    monkeypatch.setattr("src.cost_control.get_shared_state_manager", lambda: fake_sm)

    bm = TokenBudgetManager(limit=100)
    bm.set_limit(80)
    bm.reset()

    assert fake_sm.set_sync_called is False
    assert ("system:token_budget:limit", 80) in fake_sm.backend.calls
    assert ("system:token_budget:used", 0) in fake_sm.backend.calls


@pytest.mark.asyncio
async def test_budget_manager_uses_async_set_when_backend_has_no_set_sync(monkeypatch):
    class _Backend:
        pass

    class _SharedState:
        def __init__(self):
            self.backend = _Backend()
            self.set_sync_called = False
            self.async_calls = []

        def set_sync(self, key, value):
            self.set_sync_called = True
            raise AssertionError("set_sync() should not be used in running loop fallback path")

        async def set(self, key, value, agent_name="unknown"):
            self.async_calls.append((key, value, agent_name))

    fake_sm = _SharedState()
    monkeypatch.setattr("src.cost_control.get_shared_state_manager", lambda: fake_sm)

    bm = TokenBudgetManager(limit=100)
    bm.set_limit(70)
    bm.reset()

    # Allow scheduled tasks to run.
    await asyncio.sleep(0)

    assert fake_sm.set_sync_called is False
    assert ("system:token_budget:limit", 70, "cost_control") in fake_sm.async_calls
    assert ("system:token_budget:used", 0, "cost_control") in fake_sm.async_calls
