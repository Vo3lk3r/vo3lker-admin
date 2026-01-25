from unittest.mock import MagicMock

import pytest

from eval.evaluators.semantic_quality import SemanticQualityEvaluator
from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import Agent, AgentConfig
from src.llm_client import token_usage_var
from src.tracing import extract_context, inject_context, trace_operation


class MockLLMAgent(Agent):
    def __init__(self, name: str, tokens: int = 100):
        config = AgentConfig(name=name, agent_type="mock")
        super().__init__(config)
        self.tokens = tokens

    async def _execute(self, input_data: dict) -> dict:
        # Simulate LLM usage by updating the context variable in-place
        current = token_usage_var.get()
        current["total_tokens"] += self.tokens
        current["prompt_tokens"] += self.tokens // 2
        current["completion_tokens"] += self.tokens // 2
        return {"processed": True}


@pytest.mark.asyncio
async def test_token_metrics_aggregation():
    """Verify that orchestrator aggregates token usage from all agents."""
    orchestrator = AgentOrchestrator(max_workers=2)

    agent_a = MockLLMAgent("agent_a", tokens=100)
    agent_b = MockLLMAgent("agent_b", tokens=200)

    orchestrator.register_agent("agent_a", agent_a)
    orchestrator.register_agent("agent_b", agent_b, depends_on=["agent_a"])

    result = await orchestrator.run_workflow(workflow=["agent_a", "agent_b"])

    assert result.success is True
    assert result.total_token_usage["total_tokens"] == 300
    assert result.total_token_usage["prompt_tokens"] == 150
    assert result.total_token_usage["completion_tokens"] == 150

    # Verify individual agent results also have token usage
    assert result.agent_results["agent_a"].token_usage["total_tokens"] == 100
    assert result.agent_results["agent_b"].token_usage["total_tokens"] == 200


@pytest.mark.asyncio
async def test_distributed_tracing_context():
    """Verify that tracing context can be injected and extracted."""
    carrier = {}

    with trace_operation("parent_op"):
        inject_context(carrier)
        assert "traceparent" in carrier

    ctx = extract_context(carrier)
    with trace_operation("child_op", context=ctx) as child_span:
        # In a real OTel setup, we'd check span parent IDs,
        # but here we just verify the functions don't crash and handle the carrier.
        assert child_span.is_recording()


@pytest.mark.asyncio
async def test_advanced_evaluation_features():
    """Verify custom templates and real-time feedback in SemanticQualityEvaluator."""
    evaluator = SemanticQualityEvaluator()

    # Mock LLMClient.generate
    evaluator.llm.generate = MagicMock(
        return_value={
            "content": '{"completeness": 90, "clarity": 80, "reason": "Custom template worked"}',
            "usage": {"total_tokens": 10, "prompt_tokens": 5, "completion_tokens": 5},
        }
    )
    evaluator.llm.is_available = MagicMock(return_value=True)

    # 1. Test Custom Template
    custom_template = "Special evaluation of {command_type} with status {status}. Output: {output_sample}"
    feedback_received = []

    def feedback_callback(result):
        feedback_received.append(result)

    result = evaluator._score_with_claude(
        query_id="test_001",
        command_type="custom_task",
        exit_code=0,
        status="success",
        output_sample="Hello world",
        custom_template=custom_template,
        on_feedback=feedback_callback,
    )

    assert result["completeness"] == 0.9
    assert result["clarity"] == 0.8
    assert len(feedback_received) == 1
    assert feedback_received[0]["overall_score"] > 0.8

    # Verify template was formatted correctly in the call
    evaluator.llm.generate.assert_called_once()
    call_args = evaluator.llm.generate.call_args[1]
    assert "Special evaluation of custom_task with status success" in call_args["user_prompt"]
