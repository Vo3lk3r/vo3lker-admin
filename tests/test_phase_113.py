from unittest.mock import AsyncMock, patch

import pytest

from src.agents.base import AgentConfig
from src.agents.verification_agent import VerificationAgent


@pytest.mark.asyncio
async def test_verification_agent_consensus_pass():
    # Mock LLMClient to return PASS for both models
    mock_response_1 = {"content": '{"score": 90, "recommendation": "PASS", "strengths": ["good"], "weaknesses": []}'}
    mock_response_2 = {
        "content": '{"score": 95, "recommendation": "PASS", "strengths": ["excellent"], "weaknesses": []}'
    }

    with patch("src.agents.verification_agent.LLMClient") as MockClient:
        # Configure instances
        instance1 = MockClient.return_value
        instance1.generate_async = AsyncMock(side_effect=[mock_response_1, mock_response_2])

        config = AgentConfig(name="tester", agent_type="verifier")
        agent = VerificationAgent(config)

        result = await agent.run({"result_to_verify": "Some high-quality output"})

        assert result.status == "success"
        output = result.output
        assert output["consensus_status"] == "PASS"
        assert output["verified"] is True
        assert output["average_score"] == 92.5


@pytest.mark.asyncio
async def test_verification_agent_consensus_partial():
    # Mock LLMClient to return one PASS and one FAIL
    mock_response_1 = {"content": '{"score": 90, "recommendation": "PASS", "strengths": ["good"], "weaknesses": []}'}
    mock_response_2 = {
        "content": '{"score": 40, "recommendation": "FAIL", "strengths": [], "weaknesses": ["too short"]}'
    }

    with patch("src.agents.verification_agent.LLMClient") as MockClient:
        instance1 = MockClient.return_value
        instance1.generate_async = AsyncMock(side_effect=[mock_response_1, mock_response_2])

        config = AgentConfig(name="tester", agent_type="verifier")
        agent = VerificationAgent(config)

        result = await agent.run({"result_to_verify": "Ambiguous output"})

        assert result.status == "success"
        output = result.output
        assert output["consensus_status"] == "PARTIAL_CONSENSUS"
        assert output["verified"] is False
        assert output["average_score"] == 65.0
