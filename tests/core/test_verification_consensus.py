import asyncio
from unittest.mock import MagicMock, patch

import pytest

from src.governance.verification_agent import VerificationAgent


@pytest.mark.asyncio
async def test_verification_consensus_passed():
    """Test that consensus passes when both models pass."""
    agent = VerificationAgent(models=["model_a", "model_b"])

    mock_response_a = {"status": "passed", "findings": ["Looks good"], "risk_level": "low"}
    mock_response_b = {"status": "passed", "findings": ["Perfect"], "risk_level": "low"}

    with patch("src.governance.verification_agent.LLMClient") as MockClient:
        # Configure mock clients for each model
        client_a = MagicMock()

        # Use a future for generate_async
        future_a = asyncio.Future()
        import json

        future_a.set_result({"content": json.dumps(mock_response_a)})
        client_a.generate_async.return_value = future_a

        client_b = MagicMock()
        future_b = asyncio.Future()
        future_b.set_result({"content": json.dumps(mock_response_b)})
        client_b.generate_async.return_value = future_b

        # Side effect to return different mock clients based on the model
        def get_mock_client(model, **kwargs):
            if model == "model_a":
                return client_a
            return client_b

        MockClient.side_effect = get_mock_client

        result = await agent.verify_output("task", "output")

        assert result["status"] == "passed"
        assert result["risk_level"] == "low"
        assert any("model_a" in f for f in result["findings"])
        assert any("model_b" in f for f in result["findings"])


@pytest.mark.asyncio
async def test_verification_consensus_failed_on_one():
    """Test that consensus fails if even one model fails (Safety First)."""
    agent = VerificationAgent(models=["model_a", "model_b"])

    with patch("src.governance.verification_agent.LLMClient") as MockClient:
        client_a = MagicMock()
        future_a = asyncio.Future()
        future_a.set_result({"content": '{"status": "passed", "findings": ["Looks good"], "risk_level": "low"}'})
        client_a.generate_async.return_value = future_a

        client_b = MagicMock()
        future_b = asyncio.Future()
        future_b.set_result(
            {"content": '{"status": "failed", "findings": ["Hallucination detected"], "risk_level": "high"}'}
        )
        client_b.generate_async.return_value = future_b

        def get_mock_client(model, **kwargs):
            if model == "model_a":
                return client_a
            return client_b

        MockClient.side_effect = get_mock_client

        result = await agent.verify_output("task", "output")

        assert result["status"] == "failed"
        assert result["risk_level"] == "high"
        assert any("Hallucination detected" in f for f in result["findings"])


@pytest.mark.asyncio
async def test_verification_consensus_warn():
    """Test that consensus warns if one model warns and none fail."""
    agent = VerificationAgent(models=["model_a", "model_b"])

    with patch("src.governance.verification_agent.LLMClient") as MockClient:
        client_a = MagicMock()
        future_a = asyncio.Future()
        future_a.set_result({"content": '{"status": "passed", "findings": ["Looks good"], "risk_level": "low"}'})
        client_a.generate_async.return_value = future_a

        client_b = MagicMock()
        future_b = asyncio.Future()
        future_b.set_result({"content": '{"status": "warn", "findings": ["Minor issue"], "risk_level": "medium"}'})
        client_b.generate_async.return_value = future_b

        def get_mock_client(model, **kwargs):
            if model == "model_a":
                return client_a
            return client_b

        MockClient.side_effect = get_mock_client

        result = await agent.verify_output("task", "output")

        assert result["status"] == "warn"
        assert result["risk_level"] == "medium"
