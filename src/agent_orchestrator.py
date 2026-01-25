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

from src.agents.base import Agent, AgentConfig, AgentResult
from src.agents.implementations import (
    ContentProducerAgent,
    DevOpsEngineerAgent,
    FinanceControllerAgent,
    FunnelBuilderAgent,
    GeneralistAgent,
    LegalNavigatorAgent,
)
from src.agents.smart_retry import SmartRetryAgent
from src.governance.singularity import get_alignment_monitor
from src.logging_config import get_logger
from src.meta_intelligence import get_meta_synthesizer
from src.purpose_engine import get_purpose_engine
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

    total_token_usage: dict[str, int] = field(
        default_factory=lambda: {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
    )
    """Aggregated token usage for all agents in workflow"""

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
        self._semaphore = asyncio.Semaphore(max_workers)
        self._agents: dict[str, AgentNode] = {}
        self._state = SharedStateManager()
        self.meta_synthesizer = get_meta_synthesizer()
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
        use_smart_retry: bool = False,
    ) -> None:
        """
        Register an agent in the orchestrator.

        Args:
            name: Agent name (unique identifier)
            agent: Agent instance
            depends_on: Optional list of agent names this depends on
            requires_approval: If True, workflow waits for manual approval
            use_smart_retry: If True, wraps agent in SmartRetryAgent
        """
        if name in self._agents:
            raise ValueError(f"Agent {name} already registered")

        final_agent = SmartRetryAgent(agent) if use_smart_retry else agent

        node = AgentNode(
            name=name,
            agent=final_agent,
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

    async def run_autonomous_workflow(
        self,
        plan: dict[str, Any],
        context_carrier: dict[str, str] | None = None,
    ) -> WorkflowResult:
        """
        PHASE 69: Run a workflow based on an autonomous decomposition plan.
        Updates dependencies dynamically based on the plan.
        """
        steps = plan.get("steps", [])
        dependencies = plan.get("dependencies", {})
        initial_state = plan.get("initial_state", {})

        agent_names = []
        for step in steps:
            name = step.get("agent")
            if not name:
                continue
            agent_names.append(name)

            # Update dependencies if provided in the plan
            if name in dependencies and name in self._agents:
                self._agents[name].depends_on = list(set(self._agents[name].depends_on + dependencies[name]))
            elif "depends_on" in step and name in self._agents:
                self._agents[name].depends_on = list(set(self._agents[name].depends_on + step["depends_on"]))

        self.logger.info(f"PHASE 69: Executing autonomous workflow: {', '.join(agent_names)}")
        return await self.run_workflow(
            workflow=agent_names, initial_state=initial_state, context_carrier=context_carrier
        )

    async def run_workflow(
        self,
        workflow: list[str],
        initial_state: dict[str, Any] | None = None,
        context_carrier: dict[str, str] | None = None,
    ) -> WorkflowResult:
        """
        Execute agents in workflow order with dependency resolution.
        Phase 30: Singularity Equilibrium - includes Safety Interlock.

        Args:
            workflow: List of agent names to execute
            initial_state: Optional initial state dict
            context_carrier: Optional trace context carrier for distributed tracing

        Returns:
            WorkflowResult with outcomes for all agents

        Raises:
            ValueError: If workflow references unknown agents
        """
        monitor = get_alignment_monitor()
        metrics = monitor.get_drift_metrics()

        if metrics["status"] == "danger":
            error_msg = f"SAFETY INTERLOCK ACTIVE: Alignment score ({metrics['avg_alignment']:.2f}) below threshold!"
            self.logger.error(error_msg)
            return WorkflowResult(
                success=False,
                error=error_msg,
                agent_results={},
                execution_order=[],
                total_duration_seconds=0.0,
            )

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

            # Dictionary to store futures for each agent's completion
            agent_tasks: dict[str, asyncio.Task[AgentResult]] = {}
            agent_results: dict[str, AgentResult] = {}

            async def _run_agent_with_dependencies(agent_name: str) -> AgentResult:
                node = self._agents[agent_name]

                # Wait for all dependencies to complete
                if node.depends_on:
                    # Filter dependencies to only those in the current workflow
                    relevant_deps = [dep for dep in node.depends_on if dep in agent_tasks]
                    if relevant_deps:
                        dep_results = await asyncio.gather(
                            *(agent_tasks[dep] for dep in relevant_deps), return_exceptions=True
                        )

                        # Check if any dependency failed or was skipped
                        for dep_name, dep_res in zip(relevant_deps, dep_results, strict=False):
                            if isinstance(dep_res, Exception) or (
                                hasattr(dep_res, "status") and dep_res.status in ["failure", "skipped"]
                            ):
                                reason = (
                                    "failed"
                                    if isinstance(dep_res, Exception) or dep_res.status == "failure"
                                    else "skipped"
                                )
                                self.logger.warning(f"Skipping {agent_name} because dependency {dep_name} {reason}")
                                return AgentResult(
                                    agent_name=agent_name,
                                    status="skipped",
                                    output={"reason": f"Dependency {dep_name} {reason}"},
                                    duration_seconds=0.0,
                                )

                # Run the agent
                return await self._run_single_agent(agent_name)

            # Trace the entire workflow if available
            if self.tracer:
                from opentelemetry import trace

                from src.tracing import extract_context, record_span_tokens

                # Extract context from carrier if provided
                parent_context = extract_context(context_carrier) if context_carrier else None

                with self.tracer.start_as_current_span(
                    "orchestrator.workflow", context=parent_context
                ) as workflow_span:
                    workflow_span.set_attribute("workflow.agents_count", len(workflow))
                    workflow_span.set_attribute("workflow.agent_list", ",".join(workflow))

                    # Create tasks for all agents in topological order
                    for agent_name in execution_order_linear:
                        agent_tasks[agent_name] = asyncio.create_task(_run_agent_with_dependencies(agent_name))

                    # Wait for all requested agents to complete
                    requested_tasks = [agent_tasks[name] for name in workflow]
                    await asyncio.gather(*requested_tasks, return_exceptions=True)

                    # Collect results
                    executed_order: list[str] = []
                    failed_agents: list[str] = []
                    total_tokens = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}

                    for name in workflow:
                        task = agent_tasks[name]
                        if task.done():
                            try:
                                res = task.result()
                                if res.status == "skipped":
                                    continue

                                agent_results[name] = res
                                if hasattr(res, "token_usage") and res.token_usage:
                                    total_tokens["prompt_tokens"] += res.token_usage.get("prompt_tokens", 0)
                                    total_tokens["completion_tokens"] += res.token_usage.get("completion_tokens", 0)
                                    total_tokens["total_tokens"] += res.token_usage.get("total_tokens", 0)

                                if res.status == "failure":
                                    failed_agents.append(name)
                                elif res.status == "success":
                                    executed_order.append(name)
                            except Exception as e:
                                self.logger.error(f"Task for {name} raised exception: {e}")
                                agent_results[name] = AgentResult(
                                    agent_name=name, status="failure", output={}, duration_seconds=0.0, error=str(e)
                                )
                                failed_agents.append(name)

                    # Record workflow-level tokens
                    record_span_tokens(
                        workflow_span,
                        prompt=total_tokens["prompt_tokens"],
                        completion=total_tokens["completion_tokens"],
                        total=total_tokens["total_tokens"],
                    )

                    success = len(failed_agents) == 0
                    workflow_span.set_status(trace.Status(trace.StatusCode.OK if success else trace.StatusCode.ERROR))

                    # Phase 68: Record achievement if successful
                    if success:
                        purpose_engine = get_purpose_engine()
                        purpose_engine.record_evolution(
                            achievement=f"Workflow with {len(workflow)} agents completed successfully.",
                            impact=0.8,  # Default impact for successful workflow
                        )

                    return WorkflowResult(
                        success=success,
                        agent_results=agent_results,
                        execution_order=executed_order,
                        total_duration_seconds=time.time() - start_time,
                        total_token_usage=total_tokens,
                    )
            else:
                # Standard execution without tracing
                for agent_name in execution_order_linear:
                    agent_tasks[agent_name] = asyncio.create_task(_run_agent_with_dependencies(agent_name))

                requested_tasks = [agent_tasks[name] for name in workflow]
                await asyncio.gather(*requested_tasks, return_exceptions=True)

                executed_order: list[str] = []
                failed_agents: list[str] = []
                total_tokens = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}

                for name in workflow:
                    task = agent_tasks[name]
                    if task.done():
                        try:
                            res = task.result()
                            if res.status == "skipped":
                                continue
                            agent_results[name] = res
                            if hasattr(res, "token_usage") and res.token_usage:
                                total_tokens["prompt_tokens"] += res.token_usage.get("prompt_tokens", 0)
                                total_tokens["completion_tokens"] += res.token_usage.get("completion_tokens", 0)
                                total_tokens["total_tokens"] += res.token_usage.get("total_tokens", 0)
                            if res.status == "failure":
                                failed_agents.append(name)
                            elif res.status == "success":
                                executed_order.append(name)
                        except Exception as e:
                            self.logger.error(f"Task for {name} raised exception: {e}")
                            agent_results[name] = AgentResult(
                                agent_name=name, status="failure", output={}, duration_seconds=0.0, error=str(e)
                            )
                            failed_agents.append(name)

                success = len(failed_agents) == 0

                # Phase 68: Record achievement if successful
                if success:
                    purpose_engine = get_purpose_engine()
                    purpose_engine.record_evolution(
                        achievement=f"Workflow with {len(workflow)} agents completed successfully.",
                        impact=0.8,  # Default impact for successful workflow
                    )

                return WorkflowResult(
                    success=success,
                    agent_results=agent_results,
                    execution_order=executed_order,
                    total_duration_seconds=time.time() - start_time,
                    total_token_usage=total_tokens,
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
        """Run a single agent and update state with concurrency control."""
        async with self._semaphore:
            node = self._agents[agent_name]

            # Phase 68: Purpose Alignment Check
            purpose_engine = get_purpose_engine()
            alignment = purpose_engine.alignment_monitor.check_alignment(
                action=f"Agent {agent_name} executing task: {node.agent.config.goal}",
                reasoning="Automatic alignment check before agent execution.",
            )
            if alignment["alignment_score"] < 0.3:
                self.logger.critical(
                    f"PHASE 68 ALIGNMENT BLOCK: Agent {agent_name} blocked due to low alignment score ({alignment['alignment_score']})"
                )
                return AgentResult(
                    agent_name=agent_name,
                    status="failure",
                    output={},
                    duration_seconds=0.0,
                    error=f"Alignment Monitor blocked execution: {alignment['violations']}",
                )

            # Distributed Tracing for single agent
            if self.tracer:
                from opentelemetry import trace

                from src.tracing import record_span_tokens

                # Start span for agent
                with self.tracer.start_as_current_span(f"agent.{agent_name}") as span:
                    span.set_attribute("agent.name", agent_name)
                    span.set_attribute("agent.timeout", node.timeout)
                    span.set_attribute("agent.retries", node.retries)

                    result = await self._execute_agent_logic(agent_name, node)

                    # Record tokens if available in result
                    if hasattr(result, "token_usage") and result.token_usage:
                        record_span_tokens(
                            span,
                            prompt=result.token_usage.get("prompt_tokens", 0),
                            completion=result.token_usage.get("completion_tokens", 0),
                            total=result.token_usage.get("total_tokens", 0),
                        )

                    # Set span status
                    if result.status == "success":
                        span.set_status(trace.Status(trace.StatusCode.OK))
                    elif result.status == "failure":
                        span.set_status(trace.Status(trace.StatusCode.ERROR, result.error or "Unknown error"))

                    return result
            else:
                return await self._execute_agent_logic(agent_name, node)

    async def _execute_agent_logic(self, agent_name: str, node: AgentNode) -> AgentResult:
        """Inner logic for agent execution separated from tracing/concurrency."""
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

        # Phase 68: Alignment Monitoring - Check alignment before execution
        alignment_monitor = get_alignment_monitor()
        is_aligned = await alignment_monitor.check_action_alignment(agent_name=agent_name, action_details=input_data)

        if not is_aligned:
            return AgentResult(
                agent_name=agent_name,
                status="failure",
                output={},
                duration_seconds=0.0,
                error="Action blocked by AlignmentMonitor (Phase 68)",
            )

        try:
            # Run agent (thread-safe due to asyncio, assuming agent.run is async)
            result = await node.agent.run(input_data)
        except Exception as e:
            self.logger.exception(f"Unhandled exception in agent {agent_name}")
            return AgentResult(agent_name=agent_name, status="failure", output={}, duration_seconds=0.0, error=str(e))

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

        # Phase 70: Record activity for Meta-Intelligence Synthesis
        if self.meta_synthesizer:
            self.meta_synthesizer.record_activity(
                agent_name=agent_name,
                task=node.agent.config.goal,
                result={
                    "status": result.status,
                    "output": result.output,
                    "duration": result.duration_seconds,
                },
            )

        if result.status == "failure":
            self.logger.error(f"Agent {agent_name} failed: {result.error}")
        else:
            self.logger.info(f"Agent {agent_name} succeeded")

        return result

    def run_self_optimization(self) -> int:
        """
        Run a self-optimization cycle based on historical performance and feedback.

        Returns:
            Number of applied optimizations.
        """
        from src.optimization.meta_optimizer import MetaOptimizer

        optimizer = MetaOptimizer()
        optimizer.run_optimization_cycle()
        return optimizer.apply_suggestions(self)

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

    async def run_autonomous_plan(self, plan: dict[str, Any]) -> WorkflowResult:
        """
        Execute a plan generated by GoalDecompositionAgent (Phase 22).

        Args:
            plan: The plan dictionary containing 'steps', 'dependencies', and 'initial_workflow_state'.
        """
        steps = plan.get("steps", [])
        dependencies = plan.get("dependencies", {})
        initial_state = plan.get("initial_workflow_state", {})

        # Phase 68: Purpose Realization - Refine goal if present in plan
        if "goal" in plan:
            purpose_engine = get_purpose_engine()
            plan["goal"] = await purpose_engine.refine_goal(plan["goal"])

        self.logger.info(f"Executing autonomous plan with {len(steps)} steps")

        # 1. Register agents dynamically if they are not already present
        # Or synthesize them (Phase 22: Ephemeral Agent Synthesis)
        workflow_agent_names = []
        for step in steps:
            step_id = step["id"]
            agent_type = step["agent"]
            workflow_agent_names.append(step_id)

            if step_id not in self._agents:
                # Synthesize agent instance
                agent_instance = self._synthesize_agent(step_id, agent_type)
                # Apply step dependencies
                step_deps = dependencies.get(step_id, [])
                self.register_agent(step_id, agent_instance, depends_on=step_deps)
            else:
                # Update existing agent's dependencies for this specific run
                self._agents[step_id].depends_on = dependencies.get(step_id, [])

        # 2. Run the workflow
        return await self.run_workflow(workflow=workflow_agent_names, initial_state=initial_state)

    def _synthesize_agent(self, name: str, agent_type: str) -> Agent:
        """
        Phase 22: Ephemeral Agent Synthesis.
        Creates a specialized agent instance on the fly.
        """
        # Mapping of type strings to classes
        type_map = {
            "legal_nav": LegalNavigatorAgent,
            "finance_ctrl": FinanceControllerAgent,
            "devops": DevOpsEngineerAgent,
            "content": ContentProducerAgent,
            "funnel": FunnelBuilderAgent,
            "generalist": GeneralistAgent,
        }

        agent_class = type_map.get(agent_type, GeneralistAgent)
        config = AgentConfig(name=name, agent_type=agent_type)
        self.logger.info(f"Synthesized ephemeral agent: {name} (type={agent_type})")
        return agent_class(config)

    def get_state(self) -> dict[str, Any]:
        """Get a snapshot of the current shared state."""
        return self._state.dump_state()

    def reset_state(self) -> None:
        """Reset shared state."""
        self._state = SharedStateManager()
        self.logger.info("State reset")


if __name__ == "__main__":
    import argparse
    import json
    import sys

    async def main():
        parser = argparse.ArgumentParser(description="Vo3lk3r Agent Orchestrator CLI")
        parser.add_argument("--run-single-agent", type=str, help="Agent type to run")
        parser.add_argument("--input", type=str, help="JSON input for the agent")
        args = parser.parse_args()

        if args.run_single_agent:
            orchestrator = AgentOrchestrator()
            agent = orchestrator._synthesize_agent("cli_agent", args.run_single_agent)

            input_data = {}
            if args.input:
                try:
                    input_data = json.loads(args.input)
                except json.JSONDecodeError:
                    print(json.dumps({"status": "failure", "error": "Invalid JSON input"}))
                    sys.exit(1)

            result = await agent.run(input_data)
            print(
                json.dumps(
                    {
                        "status": result.status,
                        "output": result.output,
                        "error": result.error,
                        "duration": result.duration_seconds,
                    }
                )
            )
        else:
            parser.print_help()

    asyncio.run(main())


__all__ = [
    "AgentOrchestrator",
    "AgentNode",
    "WorkflowResult",
]
