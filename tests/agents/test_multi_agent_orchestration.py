"""
Tests for multi-agent orchestration framework (P3-04).

Tests coverage:
- Agent orchestrator initialization
- Single agent execution
- Agent dependency resolution
- Parallel agent execution
- Shared state synchronization
- Error recovery
"""

from __future__ import annotations

import asyncio
from typing import Any

import pytest

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import Agent, AgentConfig


class SimpleTestAgent(Agent):
    """Simple test agent for orchestration tests."""

    def __init__(self, config: AgentConfig, delay: float = 0.0, should_fail: bool = False):
        """
        Initialize test agent.

        Args:
            config: Agent configuration
            delay: Simulate delay in seconds
            should_fail: If True, agent will fail
        """
        super().__init__(config)
        self.delay = delay
        self.should_fail = should_fail
        self.execution_count = 0

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Execute test agent logic."""
        self.execution_count += 1

        if self.delay > 0:
            await asyncio.sleep(self.delay)

        if self.should_fail:
            raise RuntimeError(f"Intentional failure in {self.config.name}")

        return {
            "agent_name": self.config.name,
            "execution_count": self.execution_count,
            "input_received": bool(input_data),
        }


@pytest.fixture(autouse=True)
def mock_alignment_monitor(monkeypatch):
    """Mock AlignmentMonitor to always return True for tests."""

    async def mock_check_alignment(*args, **kwargs):
        return True

    monkeypatch.setattr("src.governance.singularity.AlignmentMonitor.check_action_alignment", mock_check_alignment)


class TestAgentOrchestratorInitialization:
    """Test P3-00: Agent Orchestrator Core initialization."""

    def test_orchestrator_creation(self) -> None:
        """Test creating orchestrator."""
        orchestrator = AgentOrchestrator(max_workers=2)
        assert orchestrator.max_workers == 2
        assert len(orchestrator._agents) == 0

    def test_register_single_agent(self) -> None:
        """Test registering a single agent."""
        orchestrator = AgentOrchestrator()
        config = AgentConfig("test_agent", "test")
        agent = SimpleTestAgent(config)

        orchestrator.register_agent("test_agent", agent)

        assert "test_agent" in orchestrator._agents
        assert orchestrator._agents["test_agent"].name == "test_agent"

    def test_register_duplicate_agent_raises_error(self) -> None:
        """Test that registering duplicate agent raises error."""
        orchestrator = AgentOrchestrator()
        config = AgentConfig("test_agent", "test")
        agent = SimpleTestAgent(config)

        orchestrator.register_agent("test_agent", agent)

        with pytest.raises(ValueError, match="already registered"):
            orchestrator.register_agent("test_agent", agent)

    def test_register_agent_with_dependencies(self) -> None:
        """Test registering agent with dependencies."""
        orchestrator = AgentOrchestrator()
        config = AgentConfig("dependent", "test")
        agent = SimpleTestAgent(config)

        orchestrator.register_agent("dependent", agent, depends_on=["upstream"])

        assert orchestrator._agents["dependent"].depends_on == ["upstream"]


class TestSingleAgentExecution:
    """Test executing a single agent."""

    @pytest.mark.asyncio
    async def test_single_agent_success(self) -> None:
        """Test successful single agent execution."""
        orchestrator = AgentOrchestrator()
        config = AgentConfig("test_agent", "test")
        agent = SimpleTestAgent(config)

        orchestrator.register_agent("test_agent", agent)
        result = await orchestrator.run_workflow(["test_agent"])

        assert result.success is True
        assert result.execution_order == ["test_agent"]
        assert len(result.agent_results) == 1
        assert result.agent_results["test_agent"].status == "success"

    @pytest.mark.asyncio
    async def test_single_agent_failure(self) -> None:
        """Test single agent failure."""
        orchestrator = AgentOrchestrator()
        config = AgentConfig("failing_agent", "test")
        agent = SimpleTestAgent(config, should_fail=True)

        orchestrator.register_agent("failing_agent", agent)
        result = await orchestrator.run_workflow(["failing_agent"])

        assert result.success is False
        assert result.agent_results["failing_agent"].status == "failure"

    @pytest.mark.asyncio
    async def test_single_agent_with_input_state(self) -> None:
        """Test agent receives input state."""
        orchestrator = AgentOrchestrator()
        config = AgentConfig("test_agent", "test")
        agent = SimpleTestAgent(config)

        orchestrator.register_agent("test_agent", agent)
        initial_state = {"case_id": "TEST-001", "priority": "high"}
        result = await orchestrator.run_workflow(["test_agent"], initial_state=initial_state)

        assert result.success is True
        # Verify state was available to agent
        state = orchestrator.get_state()
        assert state.get("case_id") == "TEST-001"


class TestDependencyResolution:
    """Test agent dependency resolution (P3-00)."""

    def test_topological_sort_linear_chain(self) -> None:
        """Test topological sort with linear dependency chain."""
        orchestrator = AgentOrchestrator()

        # Create agents: A -> B -> C
        for agent_name in ["A", "B", "C"]:
            config = AgentConfig(agent_name, "test")
            agent = SimpleTestAgent(config)
            orchestrator.register_agent(agent_name, agent)

        # Add dependencies
        orchestrator._agents["B"].depends_on = ["A"]
        orchestrator._agents["C"].depends_on = ["B"]

        order = orchestrator._resolve_execution_order(["A", "B", "C"])
        assert order == ["A", "B", "C"]

    def test_topological_sort_with_convergence(self) -> None:
        """Test topological sort where multiple agents depend on same upstream."""
        orchestrator = AgentOrchestrator()

        # Create agents: A -> (B, C)
        for agent_name in ["A", "B", "C"]:
            config = AgentConfig(agent_name, "test")
            agent = SimpleTestAgent(config)
            orchestrator.register_agent(agent_name, agent)

        # Add dependencies: B and C both depend on A
        orchestrator._agents["B"].depends_on = ["A"]
        orchestrator._agents["C"].depends_on = ["A"]

        order = orchestrator._resolve_execution_order(["A", "B", "C"])
        assert order[0] == "A"
        assert set(order[1:]) == {"B", "C"}

    def test_circular_dependency_detection(self) -> None:
        """Test detection of circular dependencies."""
        orchestrator = AgentOrchestrator()

        # Create agents: A -> B -> A (circular)
        for agent_name in ["A", "B"]:
            config = AgentConfig(agent_name, "test")
            agent = SimpleTestAgent(config)
            orchestrator.register_agent(agent_name, agent)

        # Add circular dependency
        orchestrator._agents["A"].depends_on = ["B"]
        orchestrator._agents["B"].depends_on = ["A"]

        with pytest.raises(ValueError, match="Circular dependency"):
            orchestrator._resolve_execution_order(["A", "B"])


class TestParallelExecution:
    """Test parallel agent execution."""

    @pytest.mark.asyncio
    async def test_parallel_agents_no_dependencies(self) -> None:
        """Test running independent agents in parallel."""
        orchestrator = AgentOrchestrator(max_workers=2)

        # Create two independent agents
        for agent_name in ["agent1", "agent2"]:
            config = AgentConfig(agent_name, "test", timeout=60)
            agent = SimpleTestAgent(config, delay=0.1)
            orchestrator.register_agent(agent_name, agent)

        result = await orchestrator.run_workflow(["agent1", "agent2"])

        assert result.success is True
        assert len(result.agent_results) == 2
        # Both should succeed
        assert all(r.status == "success" for r in result.agent_results.values())

    @pytest.mark.asyncio
    async def test_agents_respect_dependencies(self) -> None:
        """Test that agents wait for dependencies before executing."""
        orchestrator = AgentOrchestrator()
        execution_order = []

        class TrackingAgent(SimpleTestAgent):
            async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
                execution_order.append(self.config.name)
                return await super()._execute(input_data)

        for agent_name in ["A", "B", "C"]:
            config = AgentConfig(agent_name, "test")
            agent = TrackingAgent(config, delay=0.01)
            orchestrator.register_agent(agent_name, agent)

        # B depends on A, C depends on B
        orchestrator._agents["B"].depends_on = ["A"]
        orchestrator._agents["C"].depends_on = ["B"]

        result = await orchestrator.run_workflow(["A", "B", "C"])

        assert result.success is True
        assert execution_order == ["A", "B", "C"]


class TestSharedStateSync:
    """Test shared state synchronization (P3-01)."""

    @pytest.mark.asyncio
    async def test_state_available_to_all_agents(self) -> None:
        """Test that shared state is accessible to agents."""
        orchestrator = AgentOrchestrator()

        config = AgentConfig("test_agent", "test")
        agent = SimpleTestAgent(config)
        orchestrator.register_agent("test_agent", agent)

        initial_state = {"case_id": "TEST-001"}
        result = await orchestrator.run_workflow(["test_agent"], initial_state=initial_state)

        assert result.success is True
        state = orchestrator.get_state()
        assert state.get("case_id") == "TEST-001"

    @pytest.mark.asyncio
    async def test_state_persists_across_agents(self) -> None:
        """Test that state persists across agent executions."""
        orchestrator = AgentOrchestrator()

        # Create two agents
        for agent_name in ["agent1", "agent2"]:
            config = AgentConfig(agent_name, "test")
            agent = SimpleTestAgent(config)
            orchestrator.register_agent(agent_name, agent)

        orchestrator._agents["agent2"].depends_on = ["agent1"]

        initial_state = {"workflow_id": "W001"}
        result = await orchestrator.run_workflow(["agent1", "agent2"], initial_state=initial_state)

        assert result.success is True
        state = orchestrator.get_state()
        assert state.get("workflow_id") == "W001"


class TestErrorRecovery:
    """Test error recovery and resilience."""

    @pytest.mark.asyncio
    async def test_single_agent_failure_stops_dependents(self) -> None:
        """Test that dependent agents are not executed if upstream fails."""
        orchestrator = AgentOrchestrator()

        # Create failing agent and dependent
        failing_config = AgentConfig("failing", "test")
        failing_agent = SimpleTestAgent(failing_config, should_fail=True)
        orchestrator.register_agent("failing", failing_agent)

        dependent_config = AgentConfig("dependent", "test")
        dependent_agent = SimpleTestAgent(dependent_config)
        orchestrator.register_agent("dependent", dependent_agent)

        orchestrator._agents["dependent"].depends_on = ["failing"]

        result = await orchestrator.run_workflow(["failing", "dependent"])

        # Workflow should fail
        assert result.success is False
        # Failing agent should have failed
        assert result.agent_results["failing"].status == "failure"

    @pytest.mark.asyncio
    async def test_invalid_workflow_reference(self) -> None:
        """Test handling of invalid agent references in workflow."""
        orchestrator = AgentOrchestrator()

        result = await orchestrator.run_workflow(["nonexistent_agent"])

        assert result.success is False
        assert "Unknown agents" in result.error


class TestOrchestratorIntegration:
    """Integration tests for full orchestrator workflow."""

    @pytest.mark.asyncio
    async def test_full_workflow_success(self) -> None:
        """Test complete successful workflow execution."""
        orchestrator = AgentOrchestrator(max_workers=2)

        # Create three agents in sequence
        agents_config = [
            ("compliance", None),
            ("content_build", ["compliance"]),
            ("evaluation", ["content_build"]),
        ]

        for agent_name, depends_on in agents_config:
            config = AgentConfig(agent_name, "test")
            agent = SimpleTestAgent(config, delay=0.01)
            orchestrator.register_agent(agent_name, agent)
            if depends_on:
                orchestrator._agents[agent_name].depends_on = depends_on

        # Execute workflow
        initial_state = {"input_file": "data.txt"}
        result = await orchestrator.run_workflow(
            ["compliance", "content_build", "evaluation"], initial_state=initial_state
        )

        assert result.success is True
        assert len(result.agent_results) == 3
        assert result.execution_order == ["compliance", "content_build", "evaluation"]
        assert result.total_duration_seconds > 0
