"""
Tests for src.llm_client.py
"""

from unittest.mock import MagicMock, patch

import pytest

from src.llm_client import LLMClient


@pytest.fixture
def mock_settings():
    with patch("src.llm_client.settings") as mock_settings:
        mock_settings.azure_openai_deployment = "test-deployment"
        mock_settings.azure_openai_api_version = "2024-08-01-preview"
        mock_settings.azure_openai_endpoint = "https://test.openai.azure.com/"
        mock_settings.azure_openai_api_key = "test-key"
        mock_settings.llm_cache_enabled = False
        mock_settings.app_env = "test"  # Use test env to allow budget reset

        from src.cost_control import get_token_budget

        get_token_budget().reset()

        yield mock_settings


@pytest.fixture
def mock_azure_openai():
    with patch("src.llm_client.AzureOpenAI") as mock_cls:
        yield mock_cls


def test_llm_client_init_success(mock_settings, mock_azure_openai):
    """Verify LLMClient initializes correctly with valid settings."""
    with patch("src.llm_client.AZURE_AVAILABLE", True):
        client = LLMClient()
        assert client.client is not None
        assert client.is_available() is True
        mock_azure_openai.assert_called_once()


def test_llm_client_init_no_deps(mock_settings):
    """Verify LLMClient handles missing dependencies gracefully."""
    with patch("src.llm_client.AZURE_AVAILABLE", False):
        client = LLMClient()
        assert client.client is None
        assert client.is_available() is False


def test_llm_client_init_missing_creds(mock_settings, mock_azure_openai):
    """Verify LLMClient handles missing credentials."""
    mock_settings.azure_openai_endpoint = None
    mock_settings.openai_api_key = None
    with patch("src.llm_client.AZURE_AVAILABLE", True):
        client = LLMClient()
        assert client.client is None
        assert client.is_available() is False


def test_generate_success(mock_settings, mock_azure_openai):
    """Verify generate method returns correct structure on success."""
    with patch("src.llm_client.AZURE_AVAILABLE", True):
        client = LLMClient()

        # Mock response
        mock_response = MagicMock()
        mock_response.choices[0].message.content = "Test content"
        mock_response.usage.prompt_tokens = 10
        mock_response.usage.completion_tokens = 20
        mock_response.usage.total_tokens = 30
        mock_response.model = "test-model"

        client.client.chat.completions.create.return_value = mock_response

        result = client.generate(system_prompt="sys", user_prompt="user", max_tokens=100)

        assert result["content"] == "Test content"
        assert result["usage"]["total_tokens"] == 30
        assert result["model"] == "test-model"

        client.client.chat.completions.create.assert_called_once()


def test_generate_retry_logic(mock_settings, mock_azure_openai):
    """Verify generate retries on failure and eventually succeeds."""
    with patch("src.llm_client.AZURE_AVAILABLE", True):
        client = LLMClient()

        # Mock response
        mock_response = MagicMock()
        mock_response.choices[0].message.content = "Success after retry"
        mock_response.usage.prompt_tokens = 10
        mock_response.usage.completion_tokens = 20
        mock_response.usage.total_tokens = 30
        mock_response.model = "test-model"

        # First 2 calls raise exception, 3rd succeeds
        client.client.chat.completions.create.side_effect = [Exception("Fail 1"), Exception("Fail 2"), mock_response]

        # Use 0 delay to speed up test
        result = client.generate(system_prompt="sys", user_prompt="user", retries=3, base_delay=0.0)

        assert result["content"] == "Success after retry"
        assert client.client.chat.completions.create.call_count == 3


def test_generate_failure_exhausted_retries(mock_settings, mock_azure_openai):
    """Verify generate raises exception after exhausting retries."""
    with patch("src.llm_client.AZURE_AVAILABLE", True):
        client = LLMClient()

        client.client.chat.completions.create.side_effect = Exception("Persistent Failure")

        with pytest.raises(Exception) as excinfo:
            client.generate(system_prompt="sys", user_prompt="user", retries=2, base_delay=0.0)

        assert "Persistent Failure" in str(excinfo.value)
        assert client.client.chat.completions.create.call_count == 3  # Initial + 2 retries
