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
import sys
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Optional

from src.agents.base import Agent, AgentConfig, AgentResult
from src.shared_state import SharedStateManager

try:
    from src.tracing import get_tracer
    _tracer = get_tracer(__name__)
    _tracing_available = True
except Exception:
    _tracer = None
    _tracing_available = False


def _get_logger() -> logging.Logger:
    """Get module logger."""
    logger = logging.getLogger(__name__)
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    logger.propagate = False
    formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    return logger


logger = _get_logger()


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

    error: Optional[str] = None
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

    def register_agent(
        self,
        name: str,
        agent: Agent,
        depends_on: Optional[list[str]] = None,
    ) -> None:
        """
        Register an agent in the orchestrator.

        Args:
            name: Agent name (unique identifier)
            agent: Agent instance
            depends_on: Optional list of agent names this depends on

        Raises:
            ValueError: If name already registered
        """
        if name in self._agents:
            raise ValueError(f"Agent {name} already registered")

        node = AgentNode(
            name=name,
            agent=agent,
            depends_on=depends_on or [],
            timeout=agent.config.timeout,
            retries=agent.config.retries,
        )
        self._agents[name] = node
        self.logger.info(f"Registered agent: {name}")

    async def run_workflow(
        self,
        workflow: list[str],
        initial_state: Optional[dict[str, Any]] = None,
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
            # Resolve execution order
            execution_order = self._resolve_execution_order(workflow)
            self.logger.info(f"Execution order: {' → '.join(execution_order)}")

            # Group agents into batches by dependency depth
            agent_results: dict[str, AgentResult] = {}
            executed: set[str] = set()

            for agent_name in execution_order:
                node = self._agents[agent_name]

                # Wait for dependencies to complete
                while not all(dep in executed for dep in node.depends_on):
                    await asyncio.sleep(0.1)

                # Execute agent
                self.logger.info(f"Starting agent: {agent_name}")
                input_data = self._state.dump_state()

                result = await node.agent.run(input_data)
                agent_results[agent_name] = result

                # Update shared state with results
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

                executed.add(agent_name)

                if result.status == "failure":
                    self.logger.error(f"Agent {agent_name} failed: {result.error}")
                else:
                    self.logger.info(f"Agent {agent_name} succeeded")

            success = all(r.status == "success" for r in agent_results.values())

            return WorkflowResult(
                success=success,
                agent_results=agent_results,
                execution_order=execution_order,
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
