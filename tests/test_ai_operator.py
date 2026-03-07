"""Tests for AIOperatorAgent and its routing/classification helpers."""

import pytest

from src.agents.base import AgentConfig
from src.agents.implementations import (
    AIOperatorAgent,
    ContentProducerAgent,
    DevOpsEngineerAgent,
    FinanceControllerAgent,
    FunnelBuilderAgent,
    GeneralistAgent,
    LegalNavigatorAgent,
    _classify_request,
    _MIN_CONFIDENCE,
)


@pytest.fixture
def operator_config() -> AgentConfig:
    return AgentConfig(name="ai_operator", agent_type="AI_OPERATOR")


# ---------------------------------------------------------------------------
# Unit tests for _classify_request
# ---------------------------------------------------------------------------


class TestClassifyRequest:
    def test_legal_keywords_route_to_behoerden(self) -> None:
        category, confidence = _classify_request("Ich habe einen Widerspruch zum Jobcenter")
        assert category == "BEHOERDEN"
        assert confidence >= 0.5

    def test_finance_keywords_route_to_finanzen(self) -> None:
        category, confidence = _classify_request("Rechnung für Steuerberatung eingereicht")
        assert category == "FINANZEN"
        assert confidence >= 0.5

    def test_tech_keywords_route_to_tech(self) -> None:
        category, confidence = _classify_request("Deploy the new Docker image to production")
        assert category == "TECH"
        assert confidence >= 0.5

    def test_content_keywords_route_to_content(self) -> None:
        category, confidence = _classify_request("Write a LinkedIn post about our new product")
        assert category == "CONTENT"
        assert confidence >= 0.5

    def test_sales_keywords_route_to_sales(self) -> None:
        category, confidence = _classify_request("Optimize the sales funnel for higher conversion")
        assert category == "SALES"
        assert confidence >= 0.5

    def test_unknown_request_falls_back_to_general(self) -> None:
        category, confidence = _classify_request("Hello there")
        assert category == "GENERAL"
        assert confidence == 0.5

    def test_empty_request_falls_back_to_general(self) -> None:
        category, _ = _classify_request("")
        assert category == "GENERAL"

    def test_confidence_is_between_0_and_1(self) -> None:
        for text in [
            "deploy github workflow",
            "Jobcenter Frist Widerspruch",
            "budget rechnung steuer",
            "tiktok blog content post",
            "sales funnel leads",
            "random text",
        ]:
            _, confidence = _classify_request(text)
            assert 0.0 <= confidence <= 1.0
            assert confidence >= _MIN_CONFIDENCE


# ---------------------------------------------------------------------------
# Integration tests for AIOperatorAgent._execute
# ---------------------------------------------------------------------------


class TestAIOperatorAgent:
    @pytest.mark.asyncio
    async def test_routes_legal_request(self, operator_config: AgentConfig) -> None:
        agent = AIOperatorAgent(operator_config)
        result = await agent._execute({"request": "Widerspruch gegen Jobcenter-Bescheid einlegen"})

        assert result["action"] == "ai_operator_dispatch"
        assert result["routing"]["category"] == "BEHOERDEN"
        assert result["routing"]["agent"] == "LegalNavigatorAgent"
        assert result["routing"]["confidence"] >= 0.5
        assert "result" in result
        assert result["result"]["action"] == "legal_assessment"

    @pytest.mark.asyncio
    async def test_routes_finance_request(self, operator_config: AgentConfig) -> None:
        agent = AIOperatorAgent(operator_config)
        result = await agent._execute({"request": "Rechnung über 500 Euro für Steuerberatung"})

        assert result["routing"]["category"] == "FINANZEN"
        assert result["routing"]["agent"] == "FinanceControllerAgent"
        assert result["result"]["action"] == "financial_review"

    @pytest.mark.asyncio
    async def test_routes_devops_request(self, operator_config: AgentConfig) -> None:
        agent = AIOperatorAgent(operator_config)
        result = await agent._execute({"request": "Deploy the latest Docker build to staging"})

        assert result["routing"]["category"] == "TECH"
        assert result["routing"]["agent"] == "DevOpsEngineerAgent"
        assert result["result"]["action"] == "tech_execution"

    @pytest.mark.asyncio
    async def test_routes_content_request(self, operator_config: AgentConfig) -> None:
        agent = AIOperatorAgent(operator_config)
        result = await agent._execute({"request": "Write a LinkedIn post about our new blog article"})

        assert result["routing"]["category"] == "CONTENT"
        assert result["routing"]["agent"] == "ContentProducerAgent"
        assert result["result"]["action"] == "content_generation"

    @pytest.mark.asyncio
    async def test_routes_sales_request(self, operator_config: AgentConfig) -> None:
        agent = AIOperatorAgent(operator_config)
        result = await agent._execute({"request": "Optimize our sales funnel to improve leads conversion"})

        assert result["routing"]["category"] == "SALES"
        assert result["routing"]["agent"] == "FunnelBuilderAgent"
        assert result["result"]["action"] == "funnel_optimization"

    @pytest.mark.asyncio
    async def test_falls_back_to_generalist(self, operator_config: AgentConfig) -> None:
        agent = AIOperatorAgent(operator_config)
        result = await agent._execute({"request": "Hello, how are you?"})

        assert result["routing"]["category"] == "GENERAL"
        assert result["routing"]["agent"] == "GeneralistAgent"
        assert result["result"]["action"] == "general_response"

    @pytest.mark.asyncio
    async def test_result_includes_original_request(self, operator_config: AgentConfig) -> None:
        request_text = "Deploy to production via CI workflow"
        agent = AIOperatorAgent(operator_config)
        result = await agent._execute({"request": request_text})

        assert result["original_request"] == request_text

    @pytest.mark.asyncio
    async def test_result_has_status_field(self, operator_config: AgentConfig) -> None:
        agent = AIOperatorAgent(operator_config)
        result = await agent._execute({"request": "Run a health check on the server"})

        assert "status" in result
        # Status comes from the delegated agent; any non-empty string is acceptable
        assert isinstance(result["status"], str)
        assert result["status"]

    @pytest.mark.asyncio
    async def test_agent_run_wrapper_succeeds(self, operator_config: AgentConfig) -> None:
        """Test the full Agent.run() wrapper (retry logic, AgentResult)."""
        agent = AIOperatorAgent(operator_config)
        agent_result = await agent.run({"request": "Check GitHub CI workflow status"})

        assert agent_result.status == "success"
        assert agent_result.output["action"] == "ai_operator_dispatch"
        assert agent_result.output["routing"]["category"] == "TECH"
