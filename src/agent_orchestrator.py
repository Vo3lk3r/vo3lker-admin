"""
Agent Orchestrator - Multi-agent workflow coordination with dependency resolution.

Provides:
- Agent registration & lifecycle management
- Dependency graph resolution
- Parallel execution scheduling (asyncio)
- Error recovery & fallback logic
- Distributed tracing across agents
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any

from src.agents.base import Agent, AgentResult
from src.logging_config import get_logger
from src.shared_state import SharedStateManager

try:
    from src.tracing import get_tracer

    _tracer = get_tracer(__name__)
    _tracing_available = True
except Exception:
    _tracer = None
    _tracing_available = False


logger = get_logger(__name__)


@dataclass
class AgentNode:
    """Node in dependency graph."""

    name: str
    """Agent name"""

    agent: Agent
    """Agent instance"""

    depends_on: list[str] = field(default_factory=list)
    """List of agent names this agent depends on"""

    timeout: int = 600
    """Execution timeout"""

    retries: int = 2
    """Number of retries on failure"""

    requires_approval: bool = False
    """If True, workflow pauses before this agent runs"""


class ApprovalTimeoutError(Exception):
    """Raised when approval is not granted within timeout."""

    pass


@dataclass(frozen=True)
class WorkflowResult:
    """Result from orchestrator workflow execution."""

    success: bool
    """Whether workflow completed successfully"""

    agent_results: dict[str, AgentResult]
    """Results from each agent"""

    execution_order: list[str]
    """Order in which agents were executed"""

    total_duration_seconds: float
    """Total workflow duration"""

    error: str | None = None
    """Error message if workflow failed"""


class AgentOrchestrator:
    """
    Orchestrate multi-agent workflows with dependency resolution.

    Features:
    - Register agents with dependencies
    - Resolve execution order (topological sort)
    - Run agents in parallel respecting dependencies
    - Shared state management
    - Error recovery

    Example:
        orchestrator = AgentOrchestrator(max_workers=4)
        orchestrator.register_agent("compliance", ComplianceAgent(...))
        orchestrator.register_agent("content_build", ContentBuildAgent(...),
                                   depends_on=["compliance"])

        result = await orchestrator.run_workflow(
            initial_state={"input": "data/input.txt"},
            workflow=["compliance", "content_build"]
        )
    """

    def __init__(self, max_workers: int = 4) -> None:
        """
        Initialize orchestrator.

        Args:
            max_workers: Maximum number of agents to run in parallel
        """
        self.max_workers = max_workers
        self._agents: dict[str, AgentNode] = {}
        self._state = SharedStateManager()
        self.logger = logging.getLogger(f"{__name__}")
        if _tracing_available and _tracer:
            self.tracer = _tracer
        else:
            self.tracer = None
        self._approvals: dict[str, asyncio.Future] = {}

    def register_agent(
        self,
        name: str,
        agent: Agent,
        depends_on: list[str] | None = None,
        requires_approval: bool = False,
    ) -> None:
        """
        Register an agent in the orchestrator.

        Args:
            name: Agent name (unique identifier)
            agent: Agent instance
            depends_on: Optional list of agent names this depends on
            requires_approval: If True, workflow waits for manual approval
        """
        if name in self._agents:
            raise ValueError(f"Agent {name} already registered")

        node = AgentNode(
            name=name,
            agent=agent,
            depends_on=depends_on or [],
            timeout=agent.config.timeout,
            retries=agent.config.retries,
            requires_approval=requires_approval,
        )
        self._agents[name] = node
        self.logger.info(f"Registered agent: {name} (approval_required={requires_approval})")

    def approve_agent(self, agent_name: str) -> bool:
        """
        Grant approval for a pending agent.

        Returns:
            True if agent was waiting and approved, False otherwise
        """
        if agent_name in self._approvals and not self._approvals[agent_name].done():
            self._approvals[agent_name].set_result(True)
            return True
        return False

    def reject_agent(self, agent_name: str) -> bool:
        """
        Reject a pending agent (cancels execution).
        """
        if agent_name in self._approvals and not self._approvals[agent_name].done():
            self._approvals[agent_name].set_result(False)
            return True
        return False

    async def run_workflow(
        self,
        workflow: list[str],
        initial_state: dict[str, Any] | None = None,
    ) -> WorkflowResult:
        """
        Execute agents in workflow order with dependency resolution.

        Args:
            workflow: List of agent names to execute
            initial_state: Optional initial state dict

        Returns:
            WorkflowResult with outcomes for all agents

        Raises:
            ValueError: If workflow references unknown agents
        """
        import time

        start_time = time.time()

        # Validate workflow
        unknown_agents = [name for name in workflow if name not in self._agents]
        if unknown_agents:
            return WorkflowResult(
                success=False,
                agent_results={},
                execution_order=[],
                total_duration_seconds=time.time() - start_time,
                error=f"Unknown agents: {', '.join(unknown_agents)}",
            )

        # Initialize shared state
        if initial_state:
            for key, value in initial_state.items():
                await self._state.set(key, value, agent_name="orchestrator")

        try:
            # Resolve execution order (for info logging)
            execution_order_linear = self._resolve_execution_order(workflow)
            self.logger.info(f"Target flow: {' → '.join(execution_order_linear)}")

            # Parallel Execution Loop
            agent_results: dict[str, AgentResult] = {}
            executed: set[str] = set()
            failed: set[str] = set()

            # Agents to run (set of names)
            remaining_agents = set(workflow)

            while remaining_agents:
                # Find runnable agents:
                # 1. Dependencies are met (in executed set)
                # 2. Dependencies did not fail
                # 3. Not yet executed
                runnable_batch = []

                for agent_name in list(remaining_agents):
                    node = self._agents[agent_name]

                    # Check if dependencies failed
                    if any(dep in failed for dep in node.depends_on):
                        self.logger.warning(f"Skipping {agent_name} due to failed dependencies")
                        failed.add(agent_name)
                        remaining_agents.remove(agent_name)
                        continue

                    # Check if dependencies completed
                    if all(dep in executed for dep in node.depends_on):
                        runnable_batch.append(agent_name)

                if not runnable_batch and remaining_agents:
                    # No progress possible (should be caught by cycle check, but safety net)
                    raise RuntimeError(f"Deadlock detected. Remaining: {remaining_agents}")

                if not runnable_batch:
                    break

                # Run batch in parallel
                self.logger.info(f"Executing batch: {runnable_batch}")

                tasks = []
                for agent_name in runnable_batch:
                    remaining_agents.remove(agent_name)
                    tasks.append(self._run_single_agent(agent_name))

                # Wait for all in batch to complete
                results = await asyncio.gather(*tasks, return_exceptions=True)

                # Process results
                for agent_name, result in zip(runnable_batch, results, strict=False):
                    if isinstance(result, Exception):
                        self.logger.error(f"Agent {agent_name} crashed: {result}")
                        failed.add(agent_name)
                        # Create artificial failure result
                        agent_results[agent_name] = AgentResult(
                            agent_name=agent_name, status="failure", output={}, duration_seconds=0.0, error=str(result)
                        )
                    elif result.status == "failure":
                        failed.add(agent_name)
                        agent_results[agent_name] = result
                    else:
                        executed.add(agent_name)
                        agent_results[agent_name] = result

            success = len(failed) == 0

            return WorkflowResult(
                success=success,
                agent_results=agent_results,
                execution_order=list(executed),  # Approximate order
                total_duration_seconds=time.time() - start_time,
            )

        except Exception as e:
            error_msg = f"Orchestrator error: {str(e)}"
            self.logger.error(error_msg)
            return WorkflowResult(
                success=False,
                agent_results={},
                execution_order=[],
                total_duration_seconds=time.time() - start_time,
                error=error_msg,
            )

    async def _run_single_agent(self, agent_name: str) -> AgentResult:
        """Run a single agent and update state."""
        node = self._agents[agent_name]

        # Approval Check
        if node.requires_approval:
            self.logger.info(f"Agent {agent_name} waiting for approval...")
            await self._state.set(f"{agent_name}.status", "waiting_approval", agent_name="orchestrator")

            loop = asyncio.get_running_loop()
            approval_future = loop.create_future()
            self._approvals[agent_name] = approval_future

            try:
                approved = await asyncio.wait_for(approval_future, timeout=86400)  # 24h timeout
                del self._approvals[agent_name]

                if not approved:
                    self.logger.info(f"Agent {agent_name} was rejected.")
                    return AgentResult(
                        agent_name=agent_name,
                        status="skipped",
                        output={"reason": "Manual rejection"},
                        duration_seconds=0.0,
                    )
            except asyncio.TimeoutError as e:
                del self._approvals[agent_name]
                raise ApprovalTimeoutError(f"Agent {agent_name} timed out waiting for approval") from e

        self.logger.info(f"Starting agent: {agent_name}")

        # Get current state snapshot
        input_data = self._state.dump_state()

        try:
            # Run agent (thread-safe due to asyncio, assuming agent.run is async)
            result = await node.agent.run(input_data)
        except Exception as e:
            self.logger.exception(f"Unhandled exception in agent {agent_name}")
            return AgentResult(status="failure", output={}, duration_seconds=0.0, error=str(e))

        # Update shared state with results (thread-safe via lock)
        await self._state.set(
            f"{agent_name}.result",
            {
                "status": result.status,
                "output": result.output,
                "duration": result.duration_seconds,
            },
            agent_name="orchestrator",
            change_summary=f"Agent {agent_name} completed with status {result.status}",
        )

        if result.status == "failure":
            self.logger.error(f"Agent {agent_name} failed: {result.error}")
        else:
            self.logger.info(f"Agent {agent_name} succeeded")

        return result

    def _resolve_execution_order(self, agents: list[str]) -> list[str]:
        """
        Topological sort to resolve execution order respecting dependencies.

        Args:
            agents: List of agent names to execute

        Returns:
            Sorted list respecting dependencies

        Raises:
            ValueError: If circular dependency detected
        """
        visited: set[str] = set()
        temp_visited: set[str] = set()
        order: list[str] = []

        def visit(name: str) -> None:
            if name in visited:
                return
            if name in temp_visited:
                raise ValueError(f"Circular dependency detected involving {name}")

            temp_visited.add(name)
            node = self._agents[name]

            for dep in node.depends_on:
                if dep in self._agents:
                    visit(dep)

            temp_visited.remove(name)
            visited.add(name)
            order.append(name)

        for agent_name in agents:
            visit(agent_name)

        return order

    def get_state(self) -> SharedStateManager:
        """Get shared state manager."""
        return self._state

    def reset_state(self) -> None:
        """Reset shared state."""
        self._state = SharedStateManager()
        self.logger.info("State reset")


__all__ = [
    "AgentOrchestrator",
    "AgentNode",
    "WorkflowResult",
]
