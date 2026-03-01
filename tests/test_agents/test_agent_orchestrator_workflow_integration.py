"""Phase-5 P5-07 agent workflow integration tests."""

from __future__ import annotations

from typing import Any

import pytest

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import Agent, AgentConfig


class RecordingAgent(Agent):
    """Test agent that records observable workflow inputs."""

    def __init__(self, config: AgentConfig) -> None:
        super().__init__(config)
        self.calls = 0

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        self.calls += 1
        compliance_status = (
            input_data.get("compliance", {}).get("result", {}).get("status")
            if isinstance(input_data.get("compliance"), dict)
            else None
        )
        return {
            "calls": self.calls,
            "case_id": input_data.get("case_id"),
            "upstream_compliance_status": compliance_status,
        }


@pytest.mark.asyncio
async def test_workflow_records_agent_results_in_shared_state() -> None:
    """Workflow writes per-agent status and output into shared state."""
    orchestrator = AgentOrchestrator(max_workers=2)
    compliance = RecordingAgent(AgentConfig("compliance", "compliance"))
    content = RecordingAgent(AgentConfig("content_build", "content_build"))

    orchestrator.register_agent("compliance", compliance)
    orchestrator.register_agent("content_build", content, depends_on=["compliance"])

    result = await orchestrator.run_workflow(
        workflow=["compliance", "content_build"],
        initial_state={"case_id": "CASE-P5-07"},
    )

    assert result.success is True
    assert result.execution_order == ["compliance", "content_build"]
    assert result.agent_results["compliance"].status == "success"
    assert result.agent_results["content_build"].status == "success"

    state = orchestrator.get_state()
    assert state.get("case_id") == "CASE-P5-07"
    assert state.get("compliance.result.status") == "success"
    assert state.get("content_build.result.status") == "success"
    assert state.get("content_build.result.output.upstream_compliance_status") == "success"


@pytest.mark.asyncio
async def test_workflow_handles_unknown_agent_as_structured_failure() -> None:
    """Unknown workflow entries return a non-throwing orchestrator error result."""
    orchestrator = AgentOrchestrator()
    result = await orchestrator.run_workflow(workflow=["missing_agent"])

    assert result.success is False
    assert result.execution_order == []
    assert result.agent_results == {}
    assert result.error is not None
    assert "Unknown agents" in result.error
    assert "missing_agent" in result.error


@pytest.mark.asyncio
async def test_workflow_detects_circular_dependencies_as_error_result() -> None:
    """Circular dependencies are surfaced as orchestrator error result."""
    orchestrator = AgentOrchestrator()
    agent_a = RecordingAgent(AgentConfig("agent_a", "custom"))
    agent_b = RecordingAgent(AgentConfig("agent_b", "custom"))

    orchestrator.register_agent("agent_a", agent_a, depends_on=["agent_b"])
    orchestrator.register_agent("agent_b", agent_b, depends_on=["agent_a"])

    result = await orchestrator.run_workflow(workflow=["agent_a", "agent_b"])

    assert result.success is False
    assert result.agent_results == {}
    assert result.execution_order == []
    assert result.error is not None
    assert "Circular dependency detected" in result.error


@pytest.mark.asyncio
async def test_reset_state_clears_previous_workflow_context() -> None:
    """reset_state creates a fresh state manager for subsequent workflows."""
    orchestrator = AgentOrchestrator()
    compliance = RecordingAgent(AgentConfig("compliance", "compliance"))
    orchestrator.register_agent("compliance", compliance)

    first = await orchestrator.run_workflow(
        workflow=["compliance"],
        initial_state={"case_id": "CASE-BEFORE-RESET"},
    )
    assert first.success is True
    assert orchestrator.get_state().get("case_id") == "CASE-BEFORE-RESET"

    orchestrator.reset_state()
    assert orchestrator.get_state().get("case_id") is None

    second = await orchestrator.run_workflow(
        workflow=["compliance"],
        initial_state={"case_id": "CASE-AFTER-RESET"},
    )
    assert second.success is True
    assert orchestrator.get_state().get("case_id") == "CASE-AFTER-RESET"
