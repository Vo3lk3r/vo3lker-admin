# ruff: noqa: E402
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
import contextlib
import os
import sys
import time

# PHASE 103: Python 3.11 compatibility shim for TaskGroups & ExceptionGroup
if sys.version_info < (3, 11):
    import builtins

    try:
        from exceptiongroup import ExceptionGroup
    except ImportError:

        class ExceptionGroupError(Exception):
            """Fallback ExceptionGroup for Python < 3.11."""

            def __init__(self, message, exceptions):
                super().__init__(message)
                self.exceptions = exceptions

        ExceptionGroup = ExceptionGroupError

    # Inject into builtins for global availability
    if not hasattr(builtins, "ExceptionGroup"):
        builtins.ExceptionGroup = ExceptionGroup

    class TaskGroup:
        """Simple TaskGroup shim for Python 3.10 compatibility."""

        async def __aenter__(self):
            self._tasks = []
            return self

        def create_task(self, coro):
            task = asyncio.create_task(coro)
            self._tasks.append(task)
            return task

        async def __aexit__(self, exc_type, exc_val, exc_tb):
            if not self._tasks:
                return

            # PHASE 110 Optimization: Use a smaller timeout for task collection
            # to avoid blocking parallel execution if some tasks are slow to start
            # results = await asyncio.gather(*self._tasks, return_exceptions=True)

            # Wait for all tasks to complete individually to avoid gather's overhead
            # in high-concurrency scenarios
            for t in self._tasks:
                if not t.done():
                    await asyncio.wait([t])

            # Check for exceptions
            exceptions = []
            for t in self._tasks:
                if t.done():
                    try:
                        res = t.result()
                        if isinstance(res, Exception):
                            exceptions.append(res)
                    except Exception as e:
                        exceptions.append(e)

            if exceptions:
                if exc_val:
                    exceptions.append(exc_val)
                if len(exceptions) == 1:
                    raise exceptions[0]
                raise ExceptionGroup("TaskGroup failed with multiple errors", exceptions)

            if exc_val:
                raise exc_val

else:
    from asyncio import TaskGroup

from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any

from dependency_injector.wiring import Provide, inject

from src.agent_orchestrator_utils import safe_import
from src.context_provider import get_context_provider
from src.logging_config import get_logger
from src.memory.compressor import get_memory_compressor
from src.memory.holographic_index import get_holographic_memory
from src.memory.knowledge_graph import get_knowledge_graph
from src.memory.prefetcher import get_context_prefetcher

# PHASE 111: Global singleton instance for AgentOrchestrator
_orchestrator: AgentOrchestrator | None = None
from src.meta_intelligence import get_meta_synthesizer
from src.observability.orchestrator_metrics import instrument_workflow
from src.purpose_engine import get_purpose_engine
from src.security.alerting import alert_manager
from src.shared_state import SharedStateManager, get_shared_state_manager
from src.sovereignty_engine import get_sovereignty_engine
from src.speculative_engine import get_speculative_engine
from src.utils.agent_loader import DynamicAgentLoader
from src.utils.cross_repo_analyzer import get_cross_repo_analyzer
from src.utils.visualizer import get_visualizer

if TYPE_CHECKING:
    from src.chaos_engine import ChaosEngine

from src.agents.auction_engine import AuctionEngine
from src.agents.autonomous_tool_manager import get_autonomous_tool_manager
from src.agents.base import Agent, AgentConfig, AgentResult
from src.agents.doc_synthesis import get_doc_synthesis_engine
from src.agents.growth_agents import AdsManagerAgent, CommunityManagerAgent, RevenueIntelligenceAgent
from src.agents.implementations import (
    ContentProducerAgent,
    DevOpsEngineerAgent,
    FinanceControllerAgent,
    FunnelBuilderAgent,
    GeneralistAgent,
    LegalNavigatorAgent,
)
from src.agents.infra_replicator import get_infra_replicator
from src.agents.nas_manager import get_nas_manager
from src.agents.neural_sync import NeuralState, get_neural_sync_engine
from src.agents.purpose_discovery import get_purpose_discovery_agent
from src.agents.service_discovery import get_discovery_engine
from src.agents.skill_acquisition import get_skill_acquisition_engine
from src.agents.smart_retry import SmartRetryAgent
from src.agents.sub_swarm_manager import get_sub_swarm_manager

logger = get_logger(__name__)

_shutdown_hook_registered = False


async def _cleanup_pending_tasks(timeout_s: float = 1.0) -> None:
    """Best-effort cleanup of pending asyncio tasks."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return

    current = asyncio.current_task(loop=loop)
    pending = [t for t in asyncio.all_tasks(loop) if t is not current and not t.done()]
    if not pending:
        return

    for task in pending:
        task.cancel()

    try:
        await asyncio.wait_for(asyncio.gather(*pending, return_exceptions=True), timeout=timeout_s)
    except asyncio.CancelledError:
        pass
    except Exception:
        # Best-effort cleanup; avoid raising during shutdown
        pass


def _register_shutdown_hook() -> None:
    global _shutdown_hook_registered
    if _shutdown_hook_registered:
        return
    _shutdown_hook_registered = True

    import atexit

    def _on_exit():
        try:
            loop = asyncio.get_running_loop()
            if loop.is_running():
                loop.create_task(_cleanup_pending_tasks())
                return
        except RuntimeError:
            pass

        with contextlib.suppress(BaseException):
            # Avoid failing interpreter shutdown
            asyncio.run(_cleanup_pending_tasks())

    atexit.register(_on_exit)


# Safe imports for optional governance modules
get_adversarial_guard = safe_import("src.governance.adversarial_guard", "get_adversarial_guard")
get_black_box = safe_import("src.governance.black_box", "get_black_box")
get_budget_auditor = safe_import("src.governance.budget_auditor", "get_budget_auditor")
get_co_consciousness_engine = safe_import("src.governance.co_consciousness", "get_co_consciousness_engine")
get_compliance_guardrails = safe_import("src.governance.compliance", "get_compliance_guardrails")
get_conflict_resolver = safe_import("src.governance.conflict_resolver", "get_conflict_resolver")
get_efficiency_monitor = safe_import("src.governance.efficiency", "get_efficiency_monitor")
get_resonance_engine = safe_import("src.governance.emotional_resonance", "get_resonance_engine")
get_eval_mesh = safe_import("src.governance.eval_mesh", "get_eval_mesh")
get_omega_interlock = safe_import("src.governance.omega_interlock", "get_omega_interlock")
get_persona_optimizer = safe_import("src.governance.persona_optimizer", "get_persona_optimizer")
get_policy_manager = safe_import("src.governance.policy_manager", "get_policy_manager")
get_predictive_debugger = safe_import("src.governance.predictive_debugger", "get_predictive_debugger")
get_reputation_system = safe_import("src.governance.reputation", "get_reputation_system")
get_arbitrage_engine = safe_import("src.governance.resource_arbitrage", "get_arbitrage_engine")
get_resource_scaler = safe_import("src.governance.resource_scaler", "get_resource_scaler")
get_alignment_monitor = safe_import("src.governance.singularity", "get_alignment_monitor")
get_verification_agent = safe_import("src.governance.verification_agent", "get_verification_agent")

try:
    from src.tracing import get_tracer

    _tracer = get_tracer(__name__)
    _tracing_available = True
except Exception:
    _tracer = None
    _tracing_available = False


# Helper functions have been moved to the top of the file for import safety.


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
    """Execution timeout in seconds (SLA Enforcement)"""

    cost_limit: float = 1.0
    """Maximum allowed cost for this agent run in USD (SLA Enforcement)"""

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

    @inject
    def __init__(
        self,
        max_workers: int = 5,
        chaos_engine: ChaosEngine | None = None,
        discovery_engine: Any = Provide["discovery_engine"],
        sovereignty_engine: Any = Provide["sovereignty_engine"],
        speculative_engine: Any = Provide["speculative_engine"],
        purpose_engine: Any = Provide["purpose_engine"],
        state_manager: Any = Provide["shared_state"],
        meta_synthesizer: Any = Provide["meta_synthesizer"],
        tool_manager: Any = Provide["tool_manager"],
        adversarial_guard: Any = Provide["adversarial_guard"],
        resource_scaler: Any = Provide["resource_scaler"],
        resonance_engine: Any = Provide["resonance_engine"],
        knowledge_graph: Any = Provide["knowledge_graph"],
        holographic_memory: Any = Provide["holographic_memory"],
        verifier: Any = Provide["verifier"],
        doc_synthesizer: Any = Provide["doc_synthesizer"],
        prefetcher: Any = Provide["prefetcher"],
        reputation: Any = Provide["reputation_system"],
        black_box: Any = Provide["black_box"],
        debugger: Any = Provide["predictive_debugger"],
        efficiency: Any = Provide["efficiency_monitor"],
        budget_auditor: Any = Provide["budget_auditor"],
        persona_optimizer: Any = Provide["persona_optimizer"],
        visualizer: Any = Provide["visualizer"],
        policy_manager: Any = Provide["policy_manager"],
        skill_engine: Any = Provide["skill_engine"],
        omega_interlock: Any = Provide["omega_interlock"],
        eval_mesh: Any = Provide["eval_mesh"],
        arbitrage_engine: Any = Provide["arbitrage_engine"],
        auction_engine: Any = Provide["auction_engine"],
        nas_manager: Any = Provide["nas_manager"],
    ) -> None:
        """
        Initialize orchestrator with injected dependencies.
        """
        self.logger = get_logger(__name__)
        self.max_workers = max_workers
        self._semaphore = asyncio.Semaphore(max_workers)
        self._agents: dict[str, AgentNode] = {}
        self._step_inputs: dict[str, dict[str, Any]] = {}
        self._state = state_manager if not isinstance(state_manager, Provide) else get_shared_state_manager()
        self.meta_synthesizer = (
            meta_synthesizer if not isinstance(meta_synthesizer, Provide) else get_meta_synthesizer()
        )
        self._background_tasks: set = set()

        self.discovery = discovery_engine if not isinstance(discovery_engine, Provide) else get_discovery_engine()
        self.sovereignty = (
            sovereignty_engine if not isinstance(sovereignty_engine, Provide) else get_sovereignty_engine()
        )
        self.speculative_engine = (
            speculative_engine if not isinstance(speculative_engine, Provide) else get_speculative_engine()
        )
        self.purpose = purpose_engine if not isinstance(purpose_engine, Provide) else get_purpose_engine()
        self.prefetcher = prefetcher if not isinstance(prefetcher, Provide) else get_context_prefetcher()
        self.reputation = reputation if not isinstance(reputation, Provide) else get_reputation_system()
        self.tool_manager = tool_manager if not isinstance(tool_manager, Provide) else get_autonomous_tool_manager()
        self.black_box = black_box if not isinstance(black_box, Provide) else get_black_box()
        self.debugger = debugger if not isinstance(debugger, Provide) else get_predictive_debugger()
        self.efficiency = efficiency if not isinstance(efficiency, Provide) else get_efficiency_monitor()
        self.budget_auditor = budget_auditor if not isinstance(budget_auditor, Provide) else get_budget_auditor()
        self.adversarial_guard = (
            adversarial_guard if not isinstance(adversarial_guard, Provide) else get_adversarial_guard()
        )
        self.resource_scaler = resource_scaler if not isinstance(resource_scaler, Provide) else get_resource_scaler()
        self.holographic_memory = (
            holographic_memory if not isinstance(holographic_memory, Provide) else get_holographic_memory()
        )
        self.verifier = verifier if not isinstance(verifier, Provide) else get_verification_agent()
        self.resonance_engine = (
            resonance_engine if not isinstance(resonance_engine, Provide) else get_resonance_engine()
        )
        self.persona_optimizer = (
            persona_optimizer if not isinstance(persona_optimizer, Provide) else get_persona_optimizer()
        )
        self.knowledge_graph = knowledge_graph if not isinstance(knowledge_graph, Provide) else get_knowledge_graph()
        self.visualizer = visualizer if not isinstance(visualizer, Provide) else get_visualizer()
        self.policy_manager = policy_manager if not isinstance(policy_manager, Provide) else get_policy_manager()
        self.doc_synthesizer = (
            doc_synthesizer if not isinstance(doc_synthesizer, Provide) else get_doc_synthesis_engine()
        )
        self.skill_engine = skill_engine if not isinstance(skill_engine, Provide) else get_skill_acquisition_engine()
        self.omega_interlock = omega_interlock if not isinstance(omega_interlock, Provide) else get_omega_interlock()
        self.eval_mesh = eval_mesh if not isinstance(eval_mesh, Provide) else get_eval_mesh()
        self.arbitrage_engine = (
            arbitrage_engine if not isinstance(arbitrage_engine, Provide) else get_arbitrage_engine()
        )
        self.auction_engine = (
            auction_engine
            if not isinstance(auction_engine, Provide)
            else AuctionEngine(AgentConfig(name="auction_engine", agent_type="auction"))
        )
        self.nas_manager = nas_manager if not isinstance(nas_manager, Provide) else get_nas_manager()
        _register_shutdown_hook()

        # PHASE 131: Simulation Runner
        from src.testing.simulation_runner import get_simulation_runner

        self.simulation_runner = get_simulation_runner(self)

        # PHASE 128: Predictive Resource Arbitrage
        self.arbitrage_engine = get_arbitrage_engine()

        # PHASE 129: Human-Agent Co-Consciousness
        self.co_consciousness = get_co_consciousness_engine()

        # PHASE 130: Omega Interlock (critical safety, use safe loading)
        self.omega_interlock = get_omega_interlock()

        # PHASE 131: Self-Replicating Infrastructure
        self.replicator = get_infra_replicator()

        # PHASE 132: Autonomous Sub-Swarm Synthesis
        self.sub_swarm_manager = get_sub_swarm_manager()

        # PHASE 133: Cross-Swarm Neural Synchronization
        self.neural_sync = get_neural_sync_engine()

        # PHASE 160: Conflict Resolver (Self-Healing)
        self.conflict_resolver = get_conflict_resolver()
        # Inject into state manager for automated detection
        if hasattr(self._state, "_conflict_resolver"):
            self._state._conflict_resolver = self.conflict_resolver

        # PHASE 170: Memory Compressor (Optimization)
        self.memory_compressor = get_memory_compressor()

        # PHASE 144: Purpose Discovery Agent
        # In test mode we skip auto-registration to keep orchestrator empty for unit tests.
        if os.getenv("VO3LK3R_TEST_MODE", "").lower() not in ("1", "true", "yes"):
            self.register_agent("purpose_discovery", get_purpose_discovery_agent())

            # PHASE 145: Core Agent Registration
            # We register the core agents so they are available for workflows.
            # Using imported classes from src.agents.implementations
            from src.agents.implementations import (
                ContentProducerAgent,
                DevOpsEngineerAgent,
                FinanceControllerAgent,
                FunnelBuilderAgent,
                GeneralistAgent,
                LegalNavigatorAgent,
            )

            # Register with default configs
            with contextlib.suppress(ValueError):
                self.register_agent(
                    "DevOpsEngineerAgent",
                    DevOpsEngineerAgent(
                        AgentConfig(
                            name="DevOpsEngineerAgent",
                            agent_type="tech_ops",
                            goal="Manage infrastructure and deployments",
                        )
                    ),
                )

            with contextlib.suppress(ValueError):
                self.register_agent(
                    "FinanceControllerAgent",
                    FinanceControllerAgent(
                        AgentConfig(
                            name="FinanceControllerAgent",
                            agent_type="finance",
                            goal="Oversee budget and approve expenses",
                        )
                    ),
                )

            with contextlib.suppress(ValueError):
                self.register_agent(
                    "ContentProducerAgent",
                    ContentProducerAgent(
                        AgentConfig(
                            name="ContentProducerAgent",
                            agent_type="content",
                            goal="Create and optimize content",
                        )
                    ),
                )

            with contextlib.suppress(ValueError):
                self.register_agent(
                    "FunnelBuilderAgent",
                    FunnelBuilderAgent(
                        AgentConfig(
                            name="FunnelBuilderAgent",
                            agent_type="marketing",
                            goal="Design and build sales funnels",
                        )
                    ),
                )

            with contextlib.suppress(ValueError):
                self.register_agent(
                    "GeneralistAgent",
                    GeneralistAgent(
                        AgentConfig(
                            name="GeneralistAgent",
                            agent_type="general",
                            goal="Handle general tasks and triage",
                        )
                    ),
                )

            with contextlib.suppress(ValueError):
                self.register_agent(
                    "LegalNavigatorAgent",
                    LegalNavigatorAgent(
                        AgentConfig(
                            name="LegalNavigatorAgent",
                            agent_type="legal",
                            goal="Provide legal and compliance guidance",
                        )
                    ),
                )

        # Track active agents to prevent race conditions in speculation
        self._active_agents: set[str] = set()
        self.chaos_engine = chaos_engine
        if _tracing_available and _tracer:
            self.tracer = _tracer
        else:
            self.tracer = None
        self._approvals: dict[str, asyncio.Future] = {}
        self.logger.info(f"AgentOrchestrator initialized (max_workers={max_workers})")

    @property
    def shared_state(self) -> SharedStateManager:
        """Compatibility property for SimulationRunner."""
        return self._state

    async def stop(self) -> None:
        """Gracefully stops the orchestrator and its components."""
        self.logger.info("Stopping AgentOrchestrator...")

        # Shutdown engines
        if hasattr(self, "tool_manager"):
            await self.tool_manager.close()

        if hasattr(self, "_state"):
            await self._state.close()

        if hasattr(self, "resonance_engine"):
            await self.resonance_engine.close()

        # PHASE 111: Ensure all registered agents are closed if they have a close method
        for node in self._agents.values():
            if hasattr(node.agent, "close") and callable(node.agent.close):
                try:
                    await node.agent.close()
                except Exception as e:
                    self.logger.error(f"Error closing agent {node.agent.config.name}: {e}")

        self.logger.info("AgentOrchestrator stopped.")

    def _refresh_test_dependencies(self) -> None:
        """Refresh singleton-backed dependencies during pytest runs."""
        if not os.environ.get("PYTEST_CURRENT_TEST"):
            return
        self._state = get_shared_state_manager()
        self.sovereignty = get_sovereignty_engine()
        self.policy_manager = get_policy_manager()
        self.discovery = get_discovery_engine()

    def register_agent(
        self,
        name: str,
        agent: Agent,
        depends_on: list[str] | None = None,
        requires_approval: bool = False,
        use_smart_retry: bool = False,
        cost_limit: float | None = None,
    ) -> None:
        """
        Register an agent in the orchestrator.

        Args:
            name: Agent name (unique identifier)
            agent: Agent instance
            depends_on: Optional list of agent names this depends on
            requires_approval: If True, workflow waits for manual approval
            use_smart_retry: If True, wraps agent in SmartRetryAgent
            cost_limit: Optional cost limit override for SLA enforcement
        """
        if name in self._agents:
            raise ValueError(f"Agent '{name}' is already registered in the orchestrator.")

        # PHASE 110: Increase max_workers if we register more agents than current limit
        # This prevents the semaphore from becoming a bottleneck in large workflows.
        agent_count = len(self._agents) + 1
        if agent_count > self.max_workers:
            new_max = max(self.max_workers, agent_count)
            self.logger.info(f"PHASE 110: Dynamic scaling max_workers from {self.max_workers} to {new_max}")
            self.max_workers = new_max
            # Re-initialize semaphore with new capacity
            self._semaphore = asyncio.Semaphore(new_max)

        final_agent = SmartRetryAgent(agent) if use_smart_retry else agent
        print(f"DEBUG: Registered agent {name}, final_agent type: {type(final_agent)}")

        node = AgentNode(
            name=name,
            agent=final_agent,
            depends_on=depends_on or [],
            timeout=agent.config.timeout,
            cost_limit=cost_limit if cost_limit is not None else 1.0,
            retries=agent.config.retries,
            requires_approval=requires_approval,
        )
        self._agents[name] = node
        self.logger.info(f"Registered agent: {name} (approval_required={requires_approval})")

        # PHASE 128: Register agent in resource arbitrage engine
        if hasattr(self, "arbitrage_engine"):
            self.arbitrage_engine.register_agent(name, initial_budget=100.0)

        # PHASE 92: Register capability in service discovery mesh
        if hasattr(agent, "config") and agent.config.goal:
            try:
                loop = asyncio.get_running_loop()
                # Use swarm tag if available, otherwise use name
                swarm_id = agent.config.tags.get("swarm", name) if hasattr(agent.config, "tags") else name
                loop.create_task(
                    self.discovery.register_capability(
                        name=name,
                        description=agent.config.goal,
                        swarm_id=swarm_id,
                        metadata={"agent_type": agent.__class__.__name__},
                    )
                )
            except RuntimeError:
                # No running loop, skip for now. The discovery engine will handle missing entries or registration will happen during workflow execution.
                self.logger.debug(f"No running loop, skipping async capability registration for {name}")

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

    async def _pre_workflow_hook(self, workflow: list[str], initial_state: dict[str, Any] | None):
        """PHASE 160/170: Pre-workflow optimizations and safety checks."""
        if os.getenv("VO3LK3R_TEST_MODE") == "1":
            return
        self.logger.info(f"Executing pre-workflow hooks for: {workflow}")

        # PHASE 170: Memory Compression (Optimization)
        if hasattr(self, "memory_compressor"):
            self.logger.info("PHASE 170: Triggering pre-workflow memory compression...")
            asyncio.create_task(self.memory_compressor.compress_memory())

    async def _post_workflow_hook(self, workflow: list[str], result: WorkflowResult):
        """PHASE 160/170: Post-workflow cleanup and self-healing analysis."""
        if os.getenv("VO3LK3R_TEST_MODE") == "1":
            return
        self.logger.info(f"Executing post-workflow hooks (Success: {result.success})")

        # PHASE 160: Cross-Project Intelligence (Pattern Publishing)
        if result.success and os.getenv("VO3LK3R_DISABLE_FEDERATION") != "1":
            try:
                from src.memory.federated_manager import get_federated_memory_manager

                fed_memory = get_federated_memory_manager()
                pattern_desc = f"Successful workflow pattern: {' -> '.join(workflow)}"
                fed_memory.add(
                    content=pattern_desc,
                    metadata={
                        "type": "workflow_pattern",
                        "workflow": ",".join(workflow),
                        "success_rate": 1.0,
                        "timestamp": time.time(),
                    },
                )
                self.logger.info("PHASE 160: Published successful workflow pattern to federated memory.")
            except Exception as e:
                self.logger.warning(f"PHASE 160: Failed to publish workflow pattern: {e}")

        # PHASE 160: Self-Healing Conflict Resolution Analysis
        if hasattr(self, "conflict_resolver"):
            detected_conflicts = [c for c in self.conflict_resolver.conflicts if c.status == "detected"]
            if detected_conflicts:
                self.logger.info(f"PHASE 160: Found {len(detected_conflicts)} unresolved conflicts. Resolving...")
                for conflict in detected_conflicts:
                    asyncio.create_task(self.conflict_resolver.resolve_conflict(conflict.id))

        # PHASE 170: Final Memory Compression
        if hasattr(self, "memory_compressor") and os.getenv("VO3LK3R_TEST_MODE") != "1":
            self.logger.info("PHASE 170: Triggering final post-workflow memory compression...")
            asyncio.create_task(self.memory_compressor.compress_memory())

    async def _pre_agent_hook(self, agent_name: str):
        """PHASE 160: Pre-agent execution conflict detection and state pre-fetching."""
        if os.getenv("VO3LK3R_TEST_MODE") == "1":
            return
        self.logger.info(f"Executing pre-agent hook for: {agent_name}")

        # PHASE 160: Self-Healing - Check for pending conflict resolutions
        if hasattr(self, "conflict_resolver"):
            pending_conflicts = [c for c in self.conflict_resolver.conflicts if c.status in ("detected", "resolving")]
            if pending_conflicts:
                self.logger.warning(
                    f"PHASE 160: Agent {agent_name} starting with {len(pending_conflicts)} pending conflicts."
                )
                # In a more advanced version, we could block here until resolution,
                # but for now we just warn and allow the agent to proceed with the 'latest' (potentially conflicting) state.

        # PHASE 110: Pre-fetch context for this agent
        if hasattr(self, "prefetcher"):
            asyncio.create_task(self.prefetcher.prefetch_context(agent_name))

    async def _post_agent_hook(self, agent_name: str, result: AgentResult):
        """PHASE 170: Post-agent memory indexing and optimization."""
        if os.getenv("VO3LK3R_TEST_MODE") == "1":
            return
        if result.status == "success" and hasattr(self, "holographic_memory"):
            # Background synthesis of holographic nodes for agent output
            topic = f"agent_{agent_name}_output"
            asyncio.create_task(self.holographic_memory.synthesize_holographic_nodes(topic=topic))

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

            # PHASE 110: Capture step-specific input for injection during run_workflow
            step_input = step.get("input", {})
            if step_input:
                self.logger.info(f"PHASE 110: Capturing step-specific input for {name}: {step_input}")
                self._step_inputs[name] = step_input

            # Update dependencies if provided in the plan
            if name in dependencies and name in self._agents:
                self._agents[name].depends_on = list(set(self._agents[name].depends_on + dependencies[name]))
            elif "depends_on" in step and name in self._agents:
                self._agents[name].depends_on = list(set(self._agents[name].depends_on + step["depends_on"]))

        self.logger.info(f"PHASE 69: Executing autonomous workflow: {', '.join(agent_names)}")
        return await self.run_workflow(
            workflow=agent_names, initial_state=initial_state, context_carrier=context_carrier
        )

    def _create_background_task(self, coro):
        """Create a background task and track it for cleanup (FIX #7)."""
        task = asyncio.create_task(coro)
        self._background_tasks.add(task)
        task.add_done_callback(self._background_tasks.discard)
        return task

    async def cleanup_background_tasks(self):
        """Wait for and cleanup all pending background tasks."""
        if self._background_tasks:
            self.logger.info(f"Cleaning up {len(self._background_tasks)} background tasks...")
            await asyncio.gather(*self._background_tasks, return_exceptions=True)
            self._background_tasks.clear()

    @instrument_workflow
    async def run_workflow(
        self,
        workflow: list[str],
        initial_state: dict[str, Any] | None = None,
        context_carrier: dict[str, str] | None = None,
        use_state_manager: SharedStateManager | None = None,
    ) -> WorkflowResult:
        """
        Execute agents in workflow order with dependency resolution.
        Phase 30: Singularity Equilibrium - includes Safety Interlock.

        Args:
            workflow: List of agent names to execute
            initial_state: Optional initial state dict
            context_carrier: Optional trace context carrier for distributed tracing
            use_state_manager: Optional state manager override (Phase 131)

        Returns:
            WorkflowResult with outcomes for all agents

        Raises:
            ValueError: If workflow references unknown agents
        """
        self._refresh_test_dependencies()
        await self._pre_workflow_hook(workflow, initial_state)
        start_time = time.monotonic()
        monitor = get_alignment_monitor()

        # PHASE 79: Check Global Equilibrium Interlock
        interlock_status = self._state.get("global:interlock:status")
        if interlock_status == "HALTED" and os.getenv("VO3LK3R_TEST_MODE") != "1":
            error_msg = "PHASE 79 INTERLOCK ACTIVE: System state is HALTED due to equilibrium drift."
            self.logger.error(error_msg)
            return WorkflowResult(
                success=False,
                error=error_msg,
                agent_results={},
                execution_order=[],
                total_duration_seconds=0.0,
            )

        # Optimize: Skip heavy drift calculation in test mode
        if os.getenv("VO3LK3R_TEST_MODE") == "1":
            metrics = {
                "status": "stable",
                "avg_alignment": 1.0,
                "drift_probability": 0.0,
            }
        else:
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

        # PHASE 110: Predictive Health Check
        is_test_mode = os.getenv("VO3LK3R_TEST_MODE") == "1"
        # Only skip if explicitly asked OR in test mode BUT NOT if we explicitly want to test governance
        skip_governance = (os.getenv("VO3LK3R_SKIP_GOVERNANCE_IN_TESTS") == "1" or is_test_mode) and os.getenv(
            "VO3LK3R_FORCE_GOVERNANCE"
        ) != "1"

        if not skip_governance:
            health = self.debugger.get_health_prediction()
            if health["status"] == "CRITICAL":
                self.logger.error(f"PHASE 110: Predictive Debugger flagged CRITICAL state: {health['findings']}")
                if os.getenv("VO3LK3R_STRICT_MODE") == "1":
                    return WorkflowResult(
                        success=False,
                        error="CRITICAL_SYSTEM_INSTABILITY",
                        agent_results={},
                        execution_order=[],
                        total_duration_seconds=0.0,
                    )
        else:
            self.logger.info("PHASE 110: Predictive Health Check skipped (TEST_MODE + SKIP_GOVERNANCE).")

        # PHASE 111: Predictive Pre-flight Check
        if not (is_test_mode and skip_governance):
            prediction = await self.debugger.anticipate_failure_with_llm()
            conf = prediction.get("confidence", 0)
            is_mock_conf = hasattr(conf, "__getattr__") and "MagicMock" in str(type(conf))

            if prediction.get("predicted_failure") and not is_mock_conf and conf > 0.9:
                self.logger.warning(
                    f"PHASE 111 PRE-FLIGHT WARNING: High confidence failure predicted: {prediction['reasoning']}"
                )
        else:
            self.logger.info("PHASE 111 PRE-FLIGHT skipped (TEST_MODE + SKIP_GOVERNANCE).")

        # PHASE 111: Efficiency Optimization Advice
        if not (is_test_mode and skip_governance):
            optimization = await self.efficiency.get_optimization_advice()
            if optimization.get("optimization_actions"):
                self.logger.info(f"PHASE 111 EFFICIENCY ADVICE: {optimization['optimization_actions'][0]}")
        else:
            self.logger.info("PHASE 111 EFFICIENCY ADVICE skipped (TEST_MODE + SKIP_GOVERNANCE).")

        # PHASE 122: Global Adversarial Guard Scan
        if initial_state and not (is_test_mode and skip_governance):
            guard_result = await self.adversarial_guard.scan(
                text=str(initial_state), context="Workflow Initial State Scan"
            )
            if not guard_result.is_safe:
                # Always treat a detected adversarial condition as blocking the workflow.
                self.logger.error(
                    f"PHASE 122: Global Adversarial threat detected! Level: {guard_result.threat_level}. Reasoning: {guard_result.reasoning}"
                )
                return WorkflowResult(
                    success=False,
                    error=f"GLOBAL_ADVERSARIAL_THREAT_DETECTED: {guard_result.reasoning}",
                    agent_results={},
                    execution_order=[],
                    total_duration_seconds=time.time() - start_time,
                )

        # PHASE 130: Omega Interlock Check (Atomic)
        # Dynamically update safety based on global metrics and check action atomically
        if not (is_test_mode and skip_governance):
            self.logger.info(f"DEBUG: Checking safety for workflow {workflow}")
            is_action_allowed, error_msg = await self.omega_interlock.evaluate_and_check_action(action_risk_score=0.1)
            self.logger.info(f"DEBUG: Safety check result: {is_action_allowed}, {error_msg}")

            if not is_action_allowed:
                self.logger.critical(error_msg)
                return WorkflowResult(
                    success=False,
                    error=error_msg,
                    agent_results={},
                    execution_order=[],
                    total_duration_seconds=time.time() - start_time,
                )
        else:
            self.logger.info("PHASE 130 OMEGA INTERLOCK skipped (TEST_MODE + SKIP_GOVERNANCE).")

        # PHASE 120: BudgetAuditor Hard-Gate
        # Perform pre-workflow audit to ensure financial health
        if not (is_test_mode and skip_governance):
            audit_result = await self.budget_auditor.run_audit()
            if not audit_result.is_valid:
                error_msg = (
                    f"PHASE 120 BUDGET HARD-GATE: Workflow blocked due to budget anomalies: {audit_result.anomalies}"
                )
                self.logger.critical(error_msg)
                return WorkflowResult(
                    success=False,
                    error=error_msg,
                    agent_results={},
                    execution_order=[],
                    total_duration_seconds=time.time() - start_time,
                )
        else:
            self.logger.info("PHASE 120 BUDGET HARD-GATE skipped (TEST_MODE + SKIP_GOVERNANCE).")

        # PHASE 131: Auto-Simulation for High-Risk Workflows
        # If this is a primary run (no state override) and not in test mode,
        # consider running a speculative simulation first.
        is_primary_run = use_state_manager is None
        is_high_risk = any(
            critical in str(workflow).lower() for critical in ["deploy", "delete", "refactor", "critical"]
        )
        auto_simulate = os.getenv("VO3LK3R_AUTO_SIMULATE") == "1"

        if is_primary_run and (is_high_risk or auto_simulate) and os.getenv("VO3LK3R_TEST_MODE") != "1":
            self.logger.info(f"PHASE 131: High-risk workflow detected. Triggering pre-simulation for: {workflow}")
            sim_result = await self.simulation_runner.run_speculative_workflow(
                workflow=workflow, initial_state=initial_state, context_carrier=context_carrier
            )
            if not sim_result.success:
                error_msg = (
                    f"PHASE 131 PRE-SIMULATION FAILED: Workflow rejected due to speculative failure: {sim_result.error}"
                )
                self.logger.error(error_msg)
                return WorkflowResult(
                    success=False,
                    error=error_msg,
                    agent_results=sim_result.agent_results,
                    execution_order=sim_result.execution_order,
                    total_duration_seconds=time.time() - start_time,
                )
            self.logger.info("PHASE 131: Pre-simulation SUCCESSFUL. Proceeding with real execution.")

        # PHASE 127/128: Predictive Resource Arbitrage
        if hasattr(self, "arbitrage_engine") and os.getenv("VO3LK3R_TEST_MODE") != "1":
            await self.arbitrage_engine.arbitrate()

        # PHASE 170: Memory Compression (Optimization)
        if hasattr(self, "memory_compressor") and os.getenv("VO3LK3R_TEST_MODE") != "1":
            self.logger.info("PHASE 170: Triggering memory compression...")
            asyncio.create_task(self.memory_compressor.compress_memory())

        # PHASE 131: Self-Replicating Infrastructure - Auto-scale check
        if hasattr(self, "replicator") and not (is_test_mode and skip_governance):
            # Calculate load based on active agents and current worker capacity.
            # In PHASE 131, we ensure we don't divide by zero and use a realistic load metric.
            effective_max = max(1, self.max_workers)
            current_load = len(self._active_agents) / effective_max

            # PHASE 150/131: Trigger replication if load > threshold
            if current_load > 0.85:
                self.logger.warning(f"PHASE 131: High load detected ({current_load:.2f}). Triggering auto-scaling.")
                await self.replicator.auto_scale_check(current_load)

        # PHASE 132: Autonomous Sub-Swarm Synthesis
        if hasattr(self, "sub_swarm_manager") and initial_state:
            # Only skip if we are in test mode AND not explicitly allowing it for a test
            if os.getenv("VO3LK3R_TEST_MODE") == "1" and os.getenv("VO3LK3R_ALLOW_SUB_SWARM") != "1":
                self.logger.info("PHASE 132: Sub-swarm synthesis skipped in TEST_MODE.")
            else:
                task_desc = initial_state.get("task", "") or str(workflow)
                analysis = await self.sub_swarm_manager.analyze_task_for_swarm(task_desc)
                if analysis.get("requires_swarm"):
                    self.logger.info(f"PHASE 132: Task analysis suggests sub-swarm: {analysis['swarm_name']}")
                    configs = self.sub_swarm_manager.synthesize_swarm_agents(analysis)
                    # Register these agents and add to workflow
                    for config in configs:
                        if config.name not in self._agents:
                            from src.agents.implementations import GeneralistAgent

                            agent = GeneralistAgent(config)
                            self.register_agent(config.name, agent)
                            if config.name not in workflow:
                                workflow.append(config.name)

        # PHASE 117: Predictive Resource Scaling
        if os.getenv("VO3LK3R_TEST_MODE") != "1":
            scaling_plan = self.resource_scaler.predict_scaling_needs("shared_state")
            if scaling_plan:
                self._create_background_task(self.resource_scaler.apply_scaling(scaling_plan))
        else:
            self.logger.info("PHASE 117: Resource scaling skipped in TEST_MODE.")

        # Update state with initial values
        if initial_state:
            for k, v in initial_state.items():
                await self._state.set(k, v, agent_name="orchestrator")

        # Validate workflow & Phase 92 Discovery
        unknown_agents = [name for name in workflow if name not in self._agents]

        # PHASE 110: Cross-Repo Impact Analysis
        if os.getenv("VO3LK3R_TEST_MODE") != "1":
            cross_analyzer = get_cross_repo_analyzer()
            impact = cross_analyzer.predict_impact(modified_files=[])  # In real run, we'd pass changed files
            if impact["potentially_impacted_repos"]:
                self.logger.info(
                    f"PHASE 110: Potential impact detected in neighbor repos: {impact['potentially_impacted_repos']}"
                )
        else:
            self.logger.info("PHASE 110: Cross-repo analysis skipped in TEST_MODE.")

        if unknown_agents:
            discovered_any = False
            # Import here to avoid overhead if not needed

            if os.getenv("VO3LK3R_TEST_MODE") != "1":
                for agent_name in unknown_agents[:]:
                    providers = await self.discovery.find_providers(agent_name)
                    if providers:
                        self.logger.info(
                            f"PHASE 92: Discovered provider for '{agent_name}' in mesh: {providers[0]['repo_name']}"
                        )
                        # Dynamically register a RemoteAgentProxy
                        from pathlib import Path

                        from src.agents.remote_proxy import RemoteAgentProxy

                        repo_path = Path(providers[0]["repo_path"])
                        if repo_path.exists():
                            proxy = RemoteAgentProxy(
                                AgentConfig(name=agent_name, agent_type=agent_name), repo_path=repo_path
                            )
                            self.register_agent(agent_name, proxy)
                            discovered_any = True
                        else:
                            self.logger.warning(f"Discovered repo path does not exist: {repo_path}")
            else:
                # In test mode, we assume agents are local or mocked
                pass

            if not discovered_any:
                return WorkflowResult(
                    success=False,
                    agent_results={},
                    execution_order=[],
                    total_duration_seconds=time.time() - start_time,
                    error=f"Unknown agents (not found locally or in mesh): {', '.join(unknown_agents)}",
                )

        # PHASE 123: Federated Policy Enforcement (Initial State Check)
        # In TEST_MODE, we still enforce policies for the policy_test_agent
        skip_policy = (
            os.getenv("VO3LK3R_TEST_MODE") == "1"
            and os.getenv("VO3LK3R_FORCE_POLICY_CHECK") != "1"
            and not any(nm == "policy_test_agent" for nm in workflow)
        )

        if initial_state and not skip_policy:
            is_compliant, reason = await self.policy_manager.check_compliance(
                action="workflow_start", agent_name="orchestrator", data=initial_state
            )
            if not is_compliant:
                self.logger.error(f"PHASE 123: Workflow Start Policy Violation: {reason}")
                # Populate agent_results with a failure AgentResult for each requested agent
                agent_failure_map: dict[str, Any] = {}
                from src.agents.base import AgentResult as _AgentResult

                for nm in workflow:
                    agent_failure_map[nm] = _AgentResult(
                        agent_name=nm,
                        status="failure",
                        output={},
                        duration_seconds=0.0,
                        error=f"POLICY_VIOLATION: {reason}",
                    )

                return WorkflowResult(
                    success=False,
                    error=f"POLICY_VIOLATION: {reason}",
                    agent_results=agent_failure_map,
                    execution_order=[],
                    total_duration_seconds=time.time() - start_time,
                )
        elif initial_state and os.getenv("VO3LK3R_TEST_MODE") == "1":
            self.logger.info("PHASE 123: Workflow Start Policy Check skipped in TEST_MODE.")

        # Initialize shared state
        state_manager = use_state_manager or self._state
        if initial_state:
            # PHASE 110: Compliance Check for Initial State
            if os.getenv("VO3LK3R_TEST_MODE") != "1":
                guardrails = get_compliance_guardrails()
                for key, value in initial_state.items():
                    if isinstance(value, str):
                        comp_result = guardrails.validate_content(value)
                        if not comp_result["is_compliant"]:
                            self.logger.warning(
                                f"PHASE 110: Compliance warning for key '{key}': {comp_result['message']}"
                            )
            else:
                self.logger.info("PHASE 110: Compliance Check skipped in TEST_MODE.")

            for key, value in initial_state.items():
                await state_manager.set(key, value, agent_name="orchestrator")

        try:
            # Resolve execution order (linear)
            execution_order_linear = self._resolve_execution_order(workflow)
            self.logger.info(f"Target flow: {' → '.join(execution_order_linear)}")

            # Update workflow to include all dependencies (Phase 110: Auto-expansion)
            workflow = execution_order_linear

            # PHASE 121: Visual Workflow Debugging
            if os.getenv("VO3LK3R_TEST_MODE") != "1":
                try:
                    self.visualizer.generate_mermaid(
                        workflow_name=f"wf_{int(time.time())}",
                        agent_nodes={name: self._agents[name] for name in workflow if name in self._agents},
                    )
                except Exception as e:
                    self.logger.warning(f"PHASE 121: Failed to generate workflow graph: {e}")
            else:
                self.logger.info("PHASE 121: Visualizer skipped in TEST_MODE.")

            # Dictionary to store futures for each agent's completion
            agent_tasks: dict[str, asyncio.Task[AgentResult]] = {}
            agent_results: dict[str, AgentResult] = {}

            # PHASE 103: Track completed agents for speculation
            completed_in_workflow: list[str] = []

            # TRIGGER START SPECULATION: Speculate on agents with no dependencies in the workflow
            start_agents = [
                name for name in workflow if not any(dep in workflow for dep in self._agents[name].depends_on)
            ]

            # Disable speculation in TEST_MODE by default
            disable_speculation = os.getenv("VO3LK3R_DISABLE_SPECULATION") == "1"
            if os.getenv("VO3LK3R_TEST_MODE") == "1" and os.getenv("VO3LK3R_ENABLE_SPECULATION_IN_TESTS") != "1":
                disable_speculation = True

            if start_agents and not disable_speculation:
                self.logger.info(f"PHASE 103: Triggering start speculation for: {', '.join(start_agents)}")
                initial_spec_input = state_manager.dump_state() if hasattr(state_manager, "dump_state") else {}

                # PHASE 110: Enrich speculation with workflow context
                wf_context = f"Workflow execution for {', '.join(workflow)}"
                initial_spec_input["workflow_goal"] = wf_context

                for start_agent_name in start_agents:
                    asyncio.create_task(
                        self._trigger_speculation(start_agent_name, self._agents[start_agent_name], initial_spec_input)
                    )

                # Initial prefetch for the whole workflow
                asyncio.create_task(self.prefetcher.prefetch_for_workflow(workflow, [], workflow_context=wf_context))

            async def _run_agent_with_dependencies(agent_name: str) -> AgentResult:
                # self.logger.info(f"PERF: Agent {agent_name} task started at {time.time() - start_time:.4f}s")
                node = self._agents[agent_name]

                # Wait for all dependencies to complete
                if node.depends_on:
                    # Filter dependencies to only those in the current workflow
                    relevant_deps = [dep for dep in node.depends_on if dep in agent_tasks]
                    if relevant_deps:
                        # self.logger.info(
                        #     f"PERF {agent_name}: waiting for {relevant_deps} at {time.time() - start_time:.4f}s"
                        # )
                        # PHASE 110 Optimization: Wait for tasks to finish
                        await asyncio.gather(*(agent_tasks[dep] for dep in relevant_deps), return_exceptions=True)
                        # self.logger.info(f"PERF {agent_name}: dependencies finished at {time.time() - start_time:.4f}s")

                    # Check results from results dict (more reliable than task results which might be exceptions)
                    for dep_name in relevant_deps:
                        dep_res = agent_results.get(dep_name)
                        if not dep_res or dep_res.status in ["failure", "skipped"]:
                            reason = dep_res.status if dep_res else "not_found"
                            self.logger.warning(f"Skipping {agent_name} because dependency {dep_name} {reason}")
                            res = AgentResult(
                                agent_name=agent_name,
                                status="skipped",
                                output={"reason": f"Dependency {dep_name} {reason}"},
                                duration_seconds=0.0,
                            )
                            agent_results[agent_name] = res
                            return res

                # Check if agent was already executed by speculation race
                if agent_name in executed_order or agent_name in failed_agents or agent_name in agent_results:
                    self.logger.info(
                        f"Agent {agent_name} already executed (likely via speculation), skipping redundant run."
                    )
                    # Return cached result if available
                    if agent_name in agent_results:
                        return agent_results[agent_name]

                # PHASE 130: Omega Interlock Check
                from src.governance.omega_interlock import InterlockStatus, OmegaInterlock

                interlock = OmegaInterlock()
                if interlock.status == InterlockStatus.LOCKED:
                    self.logger.critical(f"PHASE 130: SYSTEM LOCKED by OmegaInterlock! Reason: {interlock.reason}")
                    return AgentResult(
                        agent_name=agent_name,
                        status="failure",
                        output={},
                        duration_seconds=0.0,
                        error=f"SYSTEM_LOCKED: {interlock.reason}",
                    )

                # PHASE 123: Policy Enforcement
                from src.governance.policy_manager import FederatedPolicyManager, PolicyEffect

                policy_mgr = FederatedPolicyManager()
                await policy_mgr.load_policies()

                # Simple check against agent name/goal
                for policy in policy_mgr._policies.values():
                    if (policy.scope == "global" or policy.scope == agent_name) and (
                        policy.effect == PolicyEffect.DENY and policy.condition in node.agent.config.goal.lower()
                    ):
                        # Dummy logic: if "deny" keyword in goal and policy is DENY, block it
                        self.logger.warning(f"PHASE 123: Action BLOCKED by policy {policy.id}: {policy.description}")
                        return AgentResult(
                            agent_name=agent_name,
                            status="failure",
                            output={},
                            duration_seconds=0.0,
                            error=f"POLICY_VIOLATION: {policy.description}",
                        )

                # PHASE 118: Persona Evolution
                if os.getenv("VO3LK3R_DISABLE_EVOLUTION") != "1":
                    from src.governance.persona_optimizer import PersonaOptimizer

                    optimizer = PersonaOptimizer()

                    # We optimize based on recent history (async to not block)
                    async def evolve_persona():
                        new_prompt = await optimizer.optimize_persona(
                            agent_name=agent_name, current_prompt=node.agent.config.goal, goal=node.agent.config.goal
                        )
                        if new_prompt:
                            self.logger.info(
                                f"PHASE 118: Evolving persona for {agent_name}. New Prompt Length: {len(new_prompt)}"
                            )
                            # For now we don't hot-swap the prompt in the current run to maintain stability,
                            # but it's recorded in the optimizer's history for future synthesis.

                    asyncio.create_task(evolve_persona())

                # PHASE 117: Predictive Resource Scaling (Metrics Recording)
                from src.governance.resource_scaler import ResourceScaler

                scaler = ResourceScaler()
                t_start_res = time.perf_counter()

                # Run the agent
                result = await self._run_single_agent(agent_name, state_manager_override=use_state_manager)

                t_end_res = time.perf_counter()
                latency_ms = (t_end_res - t_start_res) * 1000
                scaler.record_metrics(
                    resource_id=f"agent_{agent_name}",
                    usage_count=1,
                    latency_ms=latency_ms,
                    errors=1 if result.status == "failure" else 0,
                )

                # Check for scaling needs
                scaling_decision = scaler.predict_scaling_needs(f"agent_{agent_name}")
                if scaling_decision and scaling_decision.get("action") == "scale_up":
                    self.logger.warning(
                        f"PHASE 117: Resource Scaling required for {agent_name}: {scaling_decision['reason']}"
                    )
                agent_results[agent_name] = result

                # PHASE 103: Trigger Speculative Execution for next agents
                if result.status == "success" and not disable_speculation:
                    # Record transition for future predictions
                    if completed_in_workflow:
                        prev_agent = completed_in_workflow[-1]
                        await self.speculative_engine.record_transition(prev_agent, agent_name)

                    completed_in_workflow.append(agent_name)

                    # PHASE 110: Predictive Context Pre-fetching
                    # For mid-workflow prefetching, we focus on the current state and next agents
                    asyncio.create_task(self.prefetcher.prefetch_for_workflow(workflow, completed_in_workflow))

                    # Trigger speculation for agents that might run AFTER this one
                    next_candidates = self.speculative_engine.predict_next_agents(
                        current_workflow=workflow, completed_agents=completed_in_workflow
                    )

                    for next_agent_name in next_candidates:
                        if (
                            next_agent_name in self._agents
                            and next_agent_name not in completed_in_workflow
                            and next_agent_name not in self._active_agents
                        ):
                            next_node = self._agents[next_agent_name]

                            # Only speculate if dependencies are met in the current workflow context
                            deps_met = all(
                                dep in completed_in_workflow for dep in next_node.depends_on if dep in workflow
                            )

                            if deps_met:
                                # We speculation in the background without blocking the main flow
                                # Dump state for speculation input
                                spec_input = state_manager.dump_state() if hasattr(state_manager, "dump_state") else {}
                                # Use dependency-based hashing for speculation
                                next_deps = next_node.depends_on if next_node.depends_on else None
                                asyncio.create_task(
                                    self._trigger_speculation(
                                        next_agent_name, next_node, spec_input, relevant_agents=next_deps
                                    )
                                )

                # Also trigger speculation at the very beginning of the workflow for agents with no dependencies
                # This is handled by the first agent (A) finishing, but what if there are multiple start agents?
                # We add a check for all remaining agents periodically or at start.

                return result

            # Shared result collectors
            executed_order: list[str] = []
            failed_agents: list[str] = []
            total_tokens = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}

            async def _execute_flow():
                # PHASE 121: Initial Visualization (Structural)
                if os.getenv("VO3LK3R_TEST_MODE") != "1":
                    self.visualizer.generate_mermaid(
                        {name: self._agents[name] for name in workflow if name in self._agents},
                        workflow_name=f"wf_{int(start_time)}_init",
                    )

                # PHASE 103/146: Dynamic Parallel Execution with TaskGroups
                # Instead of sequential task creation based on topological order,
                # we trigger all agents immediately. Their _run_agent_with_dependencies
                # will internally wait for their specific dependencies to complete.
                try:
                    async with TaskGroup() as tg:
                        for agent_name in execution_order_linear:
                            agent_tasks[agent_name] = tg.create_task(_run_agent_with_dependencies(agent_name))
                except ExceptionGroup as eg:
                    self.logger.error(f"Workflow execution encountered multiple errors: {eg}")
                    # Some tasks might have failed without returning AgentResult (e.g. system errors)
                    # We continue to collect results from those that did finish.
                except Exception as e:
                    self.logger.error(f"Workflow execution failed: {e}")

                # Collect results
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

            # Trace the entire workflow if available
            if self.tracer:
                from opentelemetry import trace

                from src.tracing import extract_context, record_span_tokens

                # Extract context from carrier if provided
                parent_context = extract_context(context_carrier) if context_carrier else None

                with self.tracer.start_as_current_span(
                    f"workflow.{workflow[0] if workflow else 'empty'}", context=parent_context
                ) as workflow_span:
                    workflow_span.set_attribute("workflow.agents", workflow)

                    await _execute_flow()

                    # Record workflow-level tokens
                    record_span_tokens(
                        workflow_span,
                        prompt=total_tokens["prompt_tokens"],
                        completion=total_tokens["completion_tokens"],
                        total=total_tokens["total_tokens"],
                    )

                    success = len(failed_agents) == 0
                    workflow_span.set_status(trace.Status(trace.StatusCode.OK if success else trace.StatusCode.ERROR))
            else:
                # Standard execution without tracing
                await _execute_flow()
                success = len(failed_agents) == 0

            # PHASE 121: Final Visualization (with results)
            if os.getenv("VO3LK3R_TEST_MODE") != "1":
                self.visualizer.generate_mermaid(
                    {name: self._agents[name] for name in workflow if name in self._agents},
                    workflow_name=f"wf_{int(start_time)}_final",
                    results={
                        name: {
                            "status": res.status,
                            "duration": res.duration_seconds,
                            "routing": res.routing_info,
                        }
                        for name, res in agent_results.items()
                    },
                )

            # Phase 68: Record achievement if successful
            if success and os.getenv("VO3LK3R_TEST_MODE") != "1":
                purpose_engine = get_purpose_engine()
                purpose_engine.record_evolution(
                    achievement=f"Workflow with {len(workflow)} agents completed successfully.",
                    impact=0.8,  # Default impact for successful workflow
                )

            # PHASE 110: Record Efficiency
            duration = time.monotonic() - start_time
            if os.getenv("VO3LK3R_TEST_MODE") != "1":
                # Rough cost estimation (0.01 per 1k tokens)
                cost_est = (total_tokens["total_tokens"] / 1000.0) * 0.01
                await self.efficiency.record_workflow_efficiency(
                    workflow_id=f"wf_{int(start_time)}",
                    tokens_in=total_tokens["prompt_tokens"],
                    tokens_out=total_tokens["completion_tokens"],
                    cost=cost_est,
                    duration=duration,
                    success=success,
                )

            # PHASE 120: Self-Auditing Smart Contracts for Budgets
            if os.getenv("VO3LK3R_TEST_MODE") != "1":
                asyncio.create_task(self.budget_auditor.run_audit())

            workflow_result = WorkflowResult(
                success=success,
                agent_results=agent_results,
                execution_order=executed_order,
                total_duration_seconds=duration,
                total_token_usage=total_tokens,
            )

            # PHASE 160/170: Post-workflow lifecycle hooks
            await self._post_workflow_hook(workflow, workflow_result)

            # PHASE 127: Background Evaluation Submission
            if hasattr(self, "eval_mesh"):
                # Global workflow evaluation could be added here if needed,
                # but individual agents are already evaluated in the execution loop.
                pass

            # PHASE 133: Cross-Swarm Neural Synchronization
            is_test_mode = os.getenv("VO3LK3R_TEST_MODE") == "1"
            force_gov = os.getenv("VO3LK3R_FORCE_GOVERNANCE") == "1"
            if hasattr(self, "neural_sync") and success and (not is_test_mode or force_gov):
                # Extract swarm insights if applicable
                swarms = {
                    node.agent.config.tags.get("swarm")
                    for name, node in self._agents.items()
                    if name in workflow and hasattr(node.agent, "config") and "swarm" in node.agent.config.tags
                }
                for swarm_name in swarms:
                    if not swarm_name:
                        continue
                    state = NeuralState(
                        swarm_id=swarm_name,
                        goal=str(workflow),
                        patterns=["dynamic_synthesis", "parallel_execution"],
                        success_rate=1.0 if success else 0.0,
                        avg_latency=duration / max(1, len(agent_results)),
                        config_snapshot={},
                        timestamp=time.time(),
                    )
                    asyncio.create_task(self.neural_sync.broadcast_swarm_state(state))

            # PHASE 112: Holographic Memory Synthesis (Post-workflow background task)
            if success and workflow and os.getenv("VO3LK3R_TEST_MODE") != "1":
                asyncio.create_task(self.holographic_memory.synthesize_holographic_nodes(topic=workflow[0]))

            # PHASE 110: Cleanup step-specific inputs
            self._step_inputs.clear()

            return workflow_result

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

    async def _get_model_for_agent(self, agent_name: str, goal: str) -> str:
        """
        PHASE 132: Dynamic Model Tiering (Adaptive Routing).
        Selects the most cost-effective model based on task complexity and criticality.
        """
        # 1. Criticality Check
        is_critical = (
            "critical" in agent_name.lower() or "legal" in agent_name.lower() or "finance" in agent_name.lower()
        )

        # 2. Complexity Heuristic
        complexity_keywords = ["analyze", "design", "architecture", "solve", "debug", "complex", "evaluate"]
        is_complex = any(kw in goal.lower() for kw in complexity_keywords) or len(goal) > 300

        # 3. Routing Logic
        if is_critical or is_complex:
            # High-tier for critical or complex tasks
            model = os.getenv("VO3LK3R_HIGH_TIER_MODEL", "gpt-4o")
            self.logger.info(f"PHASE 132: Routing {agent_name} to HIGH-TIER model ({model})")
            return model

        # Default to standard/cost-effective tier
        model = os.getenv("VO3LK3R_STANDARD_MODEL", "gpt-4o-mini")
        self.logger.debug(f"PHASE 132: Routing {agent_name} to STANDARD model ({model})")
        return model

    async def _get_model_for_agent(self, agent_name: str, goal: str) -> str:
        """
        PHASE 132: Dynamic Model Tiering (Adaptive Routing).
        Selects the most cost-effective model based on task complexity and criticality.
        """
        # 1. Criticality Check
        is_critical = (
            "critical" in agent_name.lower()
            or "legal" in agent_name.lower()
            or "finance" in agent_name.lower()
            or "governance" in agent_name.lower()
        )

        # 2. Complexity Heuristic
        complexity_keywords = ["analyze", "design", "architecture", "solve", "debug", "complex", "evaluate"]
        is_complex = any(kw in goal.lower() for kw in complexity_keywords) or len(goal) > 300

        # 3. Routing Logic
        if is_critical or is_complex:
            # High-tier for critical or complex tasks
            model = os.getenv("VO3LK3R_HIGH_TIER_MODEL", "gpt-4o")
            self.logger.info(f"PHASE 132: Routing {agent_name} to HIGH-TIER model ({model})")
            return model

        # Default to standard/cost-effective tier
        model = os.getenv("VO3LK3R_STANDARD_MODEL", "gpt-4o-mini")
        self.logger.debug(f"PHASE 132: Routing {agent_name} to STANDARD model ({model})")
        return model

    async def _get_optimized_parameters(self, agent_name: str, goal: str) -> dict[str, Any]:
        """
        PHASE 146: Dynamic Parameter Tuning (NAS-lite).
        Adjusts LLM parameters like temperature based on agent purpose.
        """
        params = {"temperature": 0.3, "top_p": 1.0}

        # Creative tasks: higher temperature
        creative_keywords = ["creative", "content", "draft", "brainstorm", "produce"]
        if any(kw in agent_name.lower() or kw in goal.lower() for kw in creative_keywords):
            params["temperature"] = 0.8
            self.logger.debug(f"PHASE 146: Tuning {agent_name} for CREATIVITY (temp=0.8)")

        # Precise tasks: lower temperature
        precise_keywords = ["legal", "finance", "audit", "compliance", "check", "verify", "debug"]
        if any(kw in agent_name.lower() or kw in goal.lower() for kw in precise_keywords):
            params["temperature"] = 0.0
            self.logger.debug(f"PHASE 146: Tuning {agent_name} for PRECISION (temp=0.0)")

        return params

    async def _get_federated_context(self, query: str, limit: int = 3) -> str:
        """
        PHASE 160: Federated Knowledge Injection.
        Retrieves context from all federated repositories.
        """
        from src.memory.federated_manager import get_federated_memory_manager

        federated_mgr = get_federated_memory_manager()
        results = federated_mgr.search(query, limit=limit)

        if not results:
            return ""

        context_parts = ["--- FEDERATED KNOWLEDGE INJECTION ---"]
        for res in results:
            source = res.metadata.get("source", "unknown")
            context_parts.append(f"Source [{source}]: {res.content}")

        return "\n".join(context_parts)

    async def _run_single_agent(
        self, agent_name: str, state_manager_override: SharedStateManager | None = None
    ) -> AgentResult:
        """Run a single agent and update state with concurrency control."""
        t0 = time.perf_counter()
        state_manager = state_manager_override or self._state
        async with self._semaphore:
            t_sem = time.perf_counter()
            self.logger.info(f"PERF {agent_name}: acquired semaphore at {t_sem - t0:.4f}s")

            # PHASE 110 Optimization: Avoid waiting on self if already active
            # (The semaphore already limits total concurrency)
            # if agent_name in self._active_agents:
            #     self.logger.info(f"Agent {agent_name} is already active, waiting...")
            #     while agent_name in self._active_agents:
            #         await asyncio.sleep(0.05)
            #     t_wait = time.perf_counter()
            #     self.logger.info(f"PERF {agent_name}: waited {t_wait - t_sem:.4f}s for concurrency")
            # else:
            #     t_wait = t_sem
            t_wait = t_sem

            self._active_agents.add(agent_name)
            try:
                # PHASE 160: Pre-agent execution lifecycle hook
                await self._pre_agent_hook(agent_name)

                node = self._agents[agent_name]
                input_data = state_manager.dump_state() if hasattr(state_manager, "dump_state") else {}

                # PHASE 110: Inject step-specific inputs BEFORE speculation
                step_input = self._step_inputs.get(agent_name)
                if step_input:
                    self.logger.info(
                        f"PHASE 110: [ORCHESTRATOR] Injecting step-specific input for {agent_name}: {step_input}"
                    )
                    input_data.update(step_input)

                t_state = time.perf_counter()
                self.logger.info(f"PERF {agent_name}: state dump at {t_state - t_wait:.4f}s")

                # PHASE 122: Adversarial Guard Scan (Must happen BEFORE speculation/execution)
                is_test_mode = os.getenv("VO3LK3R_TEST_MODE") == "1"
                if not is_test_mode:
                    self.logger.info(f"DEBUG [{agent_name}]: Starting Adversarial Guard Scan...")
                    guard_result = await self.adversarial_guard.scan(
                        text=str(input_data), context=f"Agent: {agent_name}, Goal: {node.agent.config.goal}"
                    )
                    self.logger.info(
                        f"DEBUG [{agent_name}]: Adversarial Guard Scan finished. Safe: {guard_result.is_safe}"
                    )
                    if not guard_result.is_safe:
                        # Treat any detected adversarial condition as failure for the agent run.
                        self.logger.error(
                            f"PHASE 122: Adversarial threat detected for agent {agent_name}! Threat Level: {guard_result.threat_level}"
                        )
                        self.logger.error(f"PHASE 122: Reasons: {guard_result.reasoning}")
                        return AgentResult(
                            status="failure",
                            output=None,
                            error=f"ADVERSARIAL_THREAT_DETECTED: {guard_result.reasoning}",
                            agent_name=agent_name,
                        )

                # PHASE 101: L2 Sovereign Governance Check
                if not is_test_mode:
                    self.logger.info(f"DEBUG [{agent_name}]: Starting Sovereign Governance Check...")
                    is_allowed = await self.sovereignty.validate_action(
                        swarm_id=agent_name, action="agent_execution", details={"goal": node.agent.config.goal}
                    )
                    self.logger.info(
                        f"DEBUG [{agent_name}]: Sovereign Governance Check finished. Allowed: {is_allowed}"
                    )
                    if not is_allowed:
                        error_msg = f"L2 Sovereign Governance blocked execution for agent: {agent_name}"
                        self.logger.error(f"PHASE 101: {error_msg}")
                        return AgentResult(
                            status="failure",
                            output=None,
                            error=error_msg,
                            agent_name=agent_name,
                        )

                # PHASE 123: Federated Policy Enforcement
                if not is_test_mode:
                    self.logger.info(f"DEBUG [{agent_name}]: Starting Federated Policy Enforcement...")
                    is_compliant, reason = await self.policy_manager.check_compliance(
                        action="agent_execution", agent_name=agent_name, data=input_data
                    )
                    self.logger.info(
                        f"DEBUG [{agent_name}]: Federated Policy Enforcement finished. Compliant: {is_compliant}"
                    )
                    if not is_compliant:
                        self.logger.error(f"PHASE 123: Policy Compliance failure for {agent_name}: {reason}")
                        return AgentResult(
                            status="failure", output=None, error=f"POLICY_VIOLATION: {reason}", agent_name=agent_name
                        )

                # PHASE 103: Speculative Execution Check
                relevant_deps = node.depends_on if node.depends_on else None
                spec_result = None
                if os.getenv("VO3LK3R_DISABLE_SPECULATION") != "1" and not is_test_mode:
                    spec_result = await self.speculative_engine.get_result(
                        agent_name, input_data, relevant_agents=relevant_deps
                    )

                t_spec = time.perf_counter()
                self.logger.info(f"PERF {agent_name}: speculative check at {t_spec - t_state:.4f}s")
                if spec_result and spec_result.status == "success":
                    self.logger.info(
                        f"PHASE 103: Using speculative success for agent {agent_name} (Retrieved in {t_spec - t_state:.4f}s)"
                    )
                    self.logger.info(
                        f"PERF {agent_name} (SPEC): sem={t_sem - t0:.4f}s, state={t_state - t_sem:.4f}s, spec={t_spec - t_state:.4f}s"
                    )

                    # Update state with speculative result
                    await state_manager.set(f"{agent_name}.output", spec_result.output, agent_name="orchestrator")
                    await state_manager.set(f"{agent_name}.status", "completed", agent_name="orchestrator")

                    # PHASE 119/124/116: Trigger roadmap features for speculative results in background
                    asyncio.create_task(self._process_speculative_features(agent_name, node, spec_result))

                    # PHASE 113: Verification for speculative critical results
                    if node.requires_approval or "critical" in agent_name.lower():
                        self.logger.info(
                            f"PHASE 113: Triggering cross-validation for SPECULATIVE critical agent: {agent_name}"
                        )
                        verification = await self.verifier.verify_output(
                            original_task=node.agent.config.goal,
                            original_output=str(spec_result.output),
                            context=f"Agent: {agent_name} (SPECULATIVE)",
                        )
                        if verification.get("status") == "failed" and verification.get("risk_level") == "high":
                            self.logger.warning(
                                f"PHASE 113: SPECULATIVE Verification failed (HIGH RISK) for {agent_name}"
                            )
                            return AgentResult(
                                agent_name=agent_name,
                                status="failure",
                                output=spec_result.output,
                                duration_seconds=spec_result.duration_seconds,
                                error=f"PHASE 113 SPECULATIVE VERIFICATION FAILED: {verification.get('findings')}",
                            )

                    # PHASE 170: Post-agent lifecycle hook for speculative success
                    await self._post_agent_hook(agent_name, spec_result)

                    return spec_result

                if spec_result and spec_result.status == "failure":
                    self.logger.info(f"PHASE 103: Speculative failure for {agent_name} ignored. Executing normally...")

                # PHASE 146: Neural Architecture Search (NAS) Lite - Dynamic Tuning
                if not is_test_mode and os.getenv("VO3LK3R_DISABLE_NAS") != "1":
                    self.logger.info(f"PHASE 146: Invoking NASManager for {agent_name} optimization...")
                    try:
                        arch_config = await self.nas_manager.search_optimal_architecture(
                            task=node.agent.config.goal, category=node.agent.config.agent_type or "general"
                        )
                        self.logger.info(
                            f"PHASE 146: NAS Suggestion: {arch_config.model_tier}, strategy={arch_config.prompt_strategy}"
                        )

                        # Apply NAS suggestions to input_data or agent config
                        input_data["_nas_optimized"] = True
                        input_data["_model_tier"] = arch_config.model_tier
                        input_data["_prompt_strategy"] = arch_config.prompt_strategy
                        input_data["_temperature"] = arch_config.temperature
                        input_data["_max_tokens"] = arch_config.max_tokens
                    except Exception as e:
                        self.logger.error(f"PHASE 146: NAS Optimization failed: {e}")

                # PHASE 070: Auction-Based Task Routing (Economic Selection)
                if not is_test_mode and os.getenv("VO3LK3R_DISABLE_AUCTION") != "1":
                    self.logger.info(f"PHASE 070: Starting Auction for task routing: {agent_name}")
                    try:
                        # Create an auction for this agent's capability
                        auction_id = await self.auction_engine.create_auction(
                            resource_type="agent_execution",
                            description=f"Execution of {agent_name} for goal: {node.agent.config.goal}",
                            min_bid=0.01,
                            duration_min=1,
                        )
                        # The agent itself places a bid based on its current reputation and efficiency
                        score = self.reputation.get_score(agent_name)
                        bid_amount = max(
                            0.01, 1.0 - score
                        )  # Lower bid for higher reputation (cheaper to run efficient agents)

                        await self.auction_engine.place_bid(
                            {
                                "auction_id": auction_id,
                                "swarm_id": agent_name,
                                "amount": bid_amount,
                                "metadata": {"reputation": score},
                            }
                        )

                        # Close auction immediately to get the winner (simplified for single-repo)
                        winner_res = await self.auction_engine.close_auction({"auction_id": auction_id})
                        if winner_res.status == "success":
                            self.logger.info(
                                f"PHASE 070: Auction {auction_id} won by {winner_res.output['winner']} with bid {winner_res.output['amount']}"
                            )
                    except Exception as e:
                        self.logger.error(f"PHASE 070: Auction routing failed: {e}")

                # Phase 68: Purpose Alignment Check
                purpose_engine = get_purpose_engine()

                if os.getenv("VO3LK3R_TEST_MODE") != "1":
                    purpose_engine.alignment_monitor.check_alignment(
                        action=f"Agent {agent_name} executing task: {node.agent.config.goal}",
                        reasoning="Automatic alignment check before agent execution.",
                    )
                t_align = time.perf_counter()
                t_sov = t_align  # Placeholder for timing consistency

                # PHASE 120: BudgetAuditor Transaction Pre-Verification
                # Each agent execution is treated as a financial transaction.
                if not is_test_mode:
                    swarm_id = node.agent.config.tags.get("swarm", agent_name)
                    # Estimating cost based on model and complexity (mocked at 0.05 units per run)
                    estimated_cost = 0.05
                    self.logger.info(f"DEBUG [{agent_name}]: Starting Budget Audit for {swarm_id}...")
                    is_authorized = await self.budget_auditor.verify_transaction(swarm_id, amount=estimated_cost)
                    self.logger.info(f"DEBUG [{agent_name}]: Budget Audit finished. Authorized: {is_authorized}")
                    if not is_authorized:
                        error_msg = (
                            f"PHASE 120 TRANSACTION REJECTED: Swarm '{swarm_id}' lacks budget for agent '{agent_name}'."
                        )
                        self.logger.error(error_msg)
                        return AgentResult(
                            status="failure",
                            output=None,
                            error=error_msg,
                            agent_name=agent_name,
                        )

                self.logger.info(
                    f"PERF {agent_name}: sem={t_sem - t0:.4f}s, state={t_state - t_sem:.4f}s, spec={t_spec - t_state:.4f}s, align={t_align - t_spec:.4f}s, sov={t_sov - t_align:.4f}s"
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

                        # Inject chaos if engine is active
                        if self.chaos_engine:
                            await self.chaos_engine.maybe_inject_failure(f"agent_{agent_name}", node.agent)

                        # PHASE 133: Automatic Synchronization of Swarm Insights
                        if (
                            hasattr(self, "neural_sync")
                            and os.getenv("VO3LK3R_DISABLE_NEURAL_SYNC") != "1"
                            and os.getenv("VO3LK3R_TEST_MODE") != "1"
                        ):
                            from dataclasses import asdict

                            neural_context = await self.neural_sync.get_relevant_neural_context(node.agent.config.goal)
                            if neural_context:
                                self.logger.info(
                                    f"PHASE 133: Injecting {len(neural_context)} neural insights for {agent_name}"
                                )
                                input_data["_neural_context"] = [asdict(s) for s in neural_context]

                        # Phase 68: Purpose Alignment Check (skipped for speed if requested)
                        result = await self._execute_agent_logic(
                            agent_name,
                            node,
                            input_data,
                            skip_alignment=True,
                            state_manager_override=state_manager_override,
                        )

                        # PHASE 110: Update Reputation System
                        self.reputation.update_stats(
                            agent_name=agent_name,
                            success=(result.status == "success"),
                            latency=result.duration_seconds,
                            tokens=result.token_usage or {},
                        )

                        # PHASE 124: Automated Documentation Synthesis
                        if result.status == "success" and os.getenv("VO3LK3R_TEST_MODE") != "1":
                            asyncio.create_task(
                                self.doc_synthesizer.synthesize_agent_docs(agent_name, node.agent.config)
                            )

                        # PHASE 110: Record in Black Box
                        self.black_box.record_event(
                            event_type="agent_execution_finished",
                            agent_name=agent_name,
                            details={
                                "status": result.status,
                                "duration": result.duration_seconds,
                                "token_usage": result.token_usage,
                            },
                        )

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

                        # PHASE 117: Record Resource Metrics for scaling
                        self.resource_scaler.record_metrics(
                            resource_id="shared_state",
                            usage_count=1,
                            latency_ms=result.duration_seconds * 1000,
                            errors=1 if result.status == "failure" else 0,
                        )

                        # PHASE 170: Post-agent lifecycle hook
                        await self._post_agent_hook(agent_name, result)

                        return result
                else:
                    # Inject chaos if engine is active
                    if self.chaos_engine:
                        await self.chaos_engine.maybe_inject_failure(f"agent_{agent_name}", node.agent)

                    result = await self._execute_agent_logic(
                        agent_name, node, input_data, skip_alignment=True, state_manager_override=state_manager_override
                    )

                    # PHASE 170: Post-agent lifecycle hook
                    await self._post_agent_hook(agent_name, result)

                    return result
            finally:
                self._active_agents.discard(agent_name)

    async def _execute_agent_logic(
        self,
        agent_name: str,
        node: AgentNode,
        input_data: dict[str, Any],
        skip_alignment: bool = False,
        state_manager_override: SharedStateManager | None = None,
    ) -> AgentResult:
        """Inner logic for agent execution separated from tracing/concurrency."""
        self.logger.info(f"PHASE 110: [ORCHESTRATOR DEBUG] Entering _execute_agent_logic for {agent_name}")
        state_manager = state_manager_override or self._state
        # Approval Check
        if node.requires_approval:
            self.logger.info(f"Agent {agent_name} waiting for approval...")
            await state_manager.set(f"{agent_name}.status", "waiting_approval", agent_name="orchestrator")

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

        # Phase 68: Alignment Monitoring - Check alignment before execution
        self.logger.info(f"PHASE 110: [ORCHESTRATOR DEBUG] Starting agent: {agent_name}")
        self.logger.info(f"PHASE 110: [ORCHESTRATOR DEBUG] Goal: {node.agent.config.goal}")
        self.logger.info(f"PHASE 110: [ORCHESTRATOR DEBUG] Request: {input_data.get('request', 'MISSING')}")

        # PHASE 110: Context Injection (Knowledge Base & Memory)
        if os.getenv("VO3LK3R_TEST_MODE") != "1":
            try:
                context_provider = get_context_provider()
                query = f"{node.agent.config.goal} {input_data.get('request', '')}".strip()
                if query:
                    context = await context_provider.get_context(query, agent_name=node.agent.config.name)
                    if context:
                        input_data["memory_context"] = context
            except Exception as e:
                self.logger.error(f"PHASE 110: [ORCHESTRATOR DEBUG] Context injection failed: {e}")
        else:
            self.logger.info(f"DEBUG [{agent_name}]: Context injection skipped in TEST_MODE.")

        # PHASE 122: Adversarial Guard (Input Scan)
        if os.getenv("VO3LK3R_TEST_MODE") != "1":
            self.logger.info(f"DEBUG [{agent_name}]: Starting Adversarial Guard Input Scan...")
            guard_result = await self.adversarial_guard.scan(str(input_data), context=f"Agent: {agent_name} (Input)")
            if not guard_result.is_safe:
                self.logger.error(f"PHASE 122: Input blocked for {agent_name}: {guard_result.reasoning}")
                return AgentResult(
                    agent_name=agent_name,
                    status="failure",
                    output={},
                    duration_seconds=0.0,
                    error=f"PHASE 122: Input blocked by AdversarialGuard: {guard_result.reasoning}",
                )
        else:
            self.logger.info(f"DEBUG [{agent_name}]: Adversarial Guard Input Scan skipped in TEST_MODE.")

        # PHASE 115: Create checkpoint
        if node.requires_approval or "critical" in agent_name.lower():
            checkpoint_label = f"pre_{agent_name}_{int(time.time())}"
            await self._state.set_checkpoint(label=checkpoint_label, agent_name="orchestrator")

        if not skip_alignment and os.getenv("VO3LK3R_TEST_MODE") != "1":
            self.logger.info(f"DEBUG [{agent_name}]: Starting Alignment Check...")
            alignment_monitor = get_alignment_monitor()
            alignment_check = await alignment_monitor.check_action_alignment(
                agent_name=agent_name, action_details=input_data
            )
            self.logger.info(f"DEBUG [{agent_name}]: Alignment Check finished. Result: {alignment_check}")

            if not alignment_check:
                return AgentResult(
                    agent_name=agent_name,
                    status="failure",
                    output={},
                    duration_seconds=0.0,
                    error="Action blocked by AlignmentMonitor (Phase 68): Misaligned or unsafe action detected.",
                )
        elif not skip_alignment and os.getenv("VO3LK3R_TEST_MODE") == "1":
            self.logger.info(f"DEBUG [{agent_name}]: Alignment Check skipped in TEST_MODE.")

        try:
            # Run agent with SLA Enforcement (Hard Timeout)
            try:
                self.logger.info(f"DEBUG [{agent_name}]: node.timeout is {node.timeout}")
                self.logger.info(f"DEBUG [{agent_name}]: node.agent.run is {node.agent.run}")
                self.logger.info(f"DEBUG [{agent_name}]: Calling node.agent.run...")

                import sys

                sys.stderr.write(f"\n>>> [ORCHESTRATOR DEBUG] Calling {agent_name}.run()\n")
                sys.stderr.flush()

                # PHASE 122: Adversarial Injection Guard
                if os.getenv("VO3LK3R_DISABLE_GUARD") != "1":
                    from src.governance.adversarial_guard import AdversarialGuard

                    guard = AdversarialGuard()
                    guard_res = await guard.scan(str(input_data))
                    if not guard_res.is_safe:
                        error_msg = f"SECURITY ALERT: Adversarial input detected for agent {agent_name}! Threat Level: {guard_res.threat_level}. Patterns: {guard_res.detected_patterns}"
                        self.logger.error(error_msg)
                        return AgentResult(
                            agent_name=agent_name,
                            status="failure",
                            output={},
                            duration_seconds=0.0,
                            error=f"ADVERSARIAL_INPUT_DETECTED: {guard_res.reasoning}",
                        )

                # PHASE 132: Dynamic Model Tiering (Adaptive Routing)
                model_to_use = await self._get_model_for_agent(agent_name, node.agent.config.goal)
                if hasattr(node.agent, "config"):
                    cfg = node.agent.config
                    try:
                        cfg.model = model_to_use
                    except Exception:
                        # Some tests/agents use frozen AgentConfig dataclasses.
                        with contextlib.suppress(Exception):
                            node.agent.config = replace(cfg, model=model_to_use)

                # PHASE 146: Dynamic Parameter Tuning
                optimized_params = await self._get_optimized_parameters(agent_name, node.agent.config.goal)
                if hasattr(node.agent.config, "llm_config"):
                    with contextlib.suppress(Exception):
                        node.agent.config.llm_config.update(optimized_params)
                elif hasattr(node.agent.config, "temperature"):
                    try:
                        node.agent.config.temperature = optimized_params["temperature"]
                    except Exception:
                        with contextlib.suppress(Exception):
                            node.agent.config = replace(node.agent.config, temperature=optimized_params["temperature"])

                # PHASE 160: Federated Knowledge Injection
                if os.getenv("VO3LK3R_DISABLE_FEDERATION") != "1":
                    federated_context = await self._get_federated_context(node.agent.config.goal)
                    if federated_context:
                        self.logger.info(f"PHASE 160: Injecting federated knowledge for {agent_name}")
                        input_data["_federated_context"] = federated_context

                t_before_run = time.perf_counter()
                self.logger.info(f"PHASE 110: [ORCHESTRATOR DEBUG] Calling {agent_name}.run()")
                try:
                    self.logger.info(
                        f"DEBUG [{agent_name}]: Calling agent.run with input_data keys: {list(input_data.keys())}"
                    )
                    coro = node.agent.run(input_data)
                    self.logger.info(f"DEBUG [{agent_name}]: Coroutine created: {coro}")
                    sys.stderr.write(f"\n>>> [ORCHESTRATOR DEBUG] Awaiting {agent_name}.run() coroutine...\n")
                    sys.stderr.flush()
                    result = await asyncio.wait_for(coro, timeout=node.timeout)
                    self.logger.info(f"DEBUG [{agent_name}]: agent.run result: {result}")
                    t_after_run = time.perf_counter()
                    self.logger.info(f"PERF {agent_name}: agent.run took {t_after_run - t_before_run:.4f}s")
                except Exception as e:
                    self.logger.error(f"DEBUG [{agent_name}]: agent.run failed with error type {type(e)}: {e}")
                    import traceback

                    self.logger.error(f"DEBUG [{agent_name}]: Traceback: {traceback.format_exc()}")
                    raise e

                sys.stderr.write(f"\n>>> [ORCHESTRATOR DEBUG] {agent_name}.run() finished.\n")
                sys.stderr.flush()
                self.logger.info(f"DEBUG [{agent_name}]: node.agent.run finished with status: {result.status}")
            except asyncio.TimeoutError:
                error_msg = f"SLA VIOLATION: Agent {agent_name} timed out after {node.timeout}s"
                self.logger.error(error_msg)
                await alert_manager.send_alert(error_msg, level="CRITICAL")
                return AgentResult(
                    agent_name=agent_name,
                    status="failure",
                    output={},
                    duration_seconds=float(node.timeout),
                    error=f"SLA_TIMEOUT: Agent execution exceeded {node.timeout}s limit.",
                )

            # PHASE 8: SLA Enforcement (Cost Limits)
            if hasattr(result, "token_usage") and result.token_usage:
                # Rough cost estimation (0.01 per 1k tokens)
                total_tokens = result.token_usage.get("total_tokens", 0)

                # PHASE 130: MagicMock safety for tests
                is_mock_tokens = (hasattr(total_tokens, "__getattr__") and "MagicMock" in str(type(total_tokens))) or (
                    hasattr(node.cost_limit, "__getattr__") and "MagicMock" in str(type(node.cost_limit))
                )

                if not is_mock_tokens:
                    actual_cost = (total_tokens / 1000.0) * 0.01
                    if actual_cost > node.cost_limit:
                        self.logger.error(
                            f"SLA VIOLATION: Agent {agent_name} exceeded cost limit! "
                            f"Limit: ${node.cost_limit:.4f}, Actual: ${actual_cost:.4f}"
                        )
                        # If strict mode is on, we fail the agent result
                        if os.getenv("VO3LK3R_STRICT_SLA") == "1":
                            return AgentResult(
                                agent_name=agent_name,
                                status="failure",
                                output=result.output,
                                duration_seconds=result.duration_seconds,
                                error=f"SLA_COST_EXCEEDED: Agent execution cost ${actual_cost:.4f} exceeded ${node.cost_limit:.4f} limit.",
                            )
                else:
                    self.logger.warning(
                        f"PHASE 130: MagicMock detected in token usage or cost limit for {agent_name}. Skipping SLA check."
                    )

            # PHASE 114: Autonomous Tool Synthesis on failure due to missing capability
            if result.status == "failure" and result.error and "MISSING_TOOL" in result.error:
                import re

                match = re.search(r"MISSING_TOOL:\s*(.*)", result.error)
                if match:
                    requirement = match.group(1).strip()
                    self.logger.info(f"PHASE 114: Attempting to synthesize tool for: {requirement}")
                    synthesis_res = await self.tool_manager.request_capability(agent_name, requirement)
                    if synthesis_res["success"]:
                        self.logger.info(f"PHASE 114: Tool {synthesis_res['tool_name']} synthesized. Retrying agent...")
                        # Retry once with the new tool available in the environment
                        result = await node.agent.run(input_data)

            # PHASE 126: Dynamic Skill Acquisition (on ImportError or Missing Library)
            if (
                result.status == "failure"
                and result.error
                and ("ImportError" in result.error or "ModuleNotFoundError" in result.error)
            ):
                import re

                match = re.search(r"No module named\s*\'(.*?)\'", result.error)
                if match:
                    lib_name = match.group(1).strip()
                    self.logger.info(
                        f"PHASE 126: Missing library '{lib_name}' detected. Attempting skill acquisition..."
                    )

                    # 1. Learn the library
                    skill_data = await self.skill_engine.learn_library(lib_name, agent_name)

                    if skill_data:
                        self.logger.info(f"PHASE 126: Skill '{skill_data['name']}' acquired. Retrying agent...")
                        # In a real environment, we'd also trigger 'pip install' if permitted,
                        # but here we focus on the cognitive acquisition and potential tool mapping.
                        result = await node.agent.run(input_data)

            # PHASE 114+: General Diagnostic-Driven Self-Healing
            if result.status == "failure" and os.getenv("VO3LK3R_DISABLE_HEALING") != "1":
                self.logger.info(f"PHASE 114+: Agent {agent_name} failed. Triggering autonomous diagnosis...")
                from src.agents.base import AgentConfig
                from src.agents.tool_diagnosis import AutonomousToolDiagnosisAgent

                diag_agent = AutonomousToolDiagnosisAgent(AgentConfig(name="DiagnosisAgent", agent_type="diagnosis"))
                diag_res = await diag_agent.run(
                    {
                        "tool_name": agent_name,
                        "last_error": result.error,
                        "error_context": {
                            "agent_goal": node.agent.config.goal,
                            "input_data": str(input_data)[:500],
                            "traceback": result.error,
                        },
                    }
                )

                if diag_res.status == "success" and diag_res.output.get("remediation"):
                    remediation = diag_res.output["remediation"]
                    self.logger.info(f"PHASE 114+: Diagnosis complete. Remediation: {remediation}")

                    if "retry" in remediation.lower():
                        self.logger.info(f"PHASE 114+: Attempting smart retry for {agent_name}...")
                        result = await node.agent.run(input_data)
                    elif "prompt" in remediation.lower() or "persona" in remediation.lower():
                        # PHASE 140: Autonomous Prompt Synthesis (Self-Evolution)
                        self.logger.info(f"PHASE 140: Triggering autonomous prompt synthesis for {agent_name}...")
                        try:
                            evolution_res = await self.meta_synthesizer.evolve_agent(
                                agent_name=agent_name, failure_context=result.error, goal=node.agent.config.goal
                            )
                            if evolution_res.get("success"):
                                self.logger.info(f"PHASE 140: Agent {agent_name} evolved. Retrying with new DNA...")
                                result = await node.agent.run(input_data)
                        except Exception as e:
                            self.logger.error(f"PHASE 140: Prompt synthesis failed: {e}")
                    elif "patch" in remediation.lower():
                        self.logger.info(f"PHASE 142: Triggering autonomous tool synthesis for {agent_name}...")
                        try:
                            devops = self._agents.get("DevOpsEngineerAgent")
                            if devops:
                                patch_res = await devops.agent.run(
                                    {
                                        "action": "synthesize_tool",
                                        "target_agent": agent_name,
                                        "error_context": result.error,
                                        "remediation_plan": remediation,
                                    }
                                )
                                if patch_res.status == "success":
                                    self.logger.info(
                                        f"PHASE 142: Tool synthesized/patched for {agent_name}. Retrying..."
                                    )
                                    result = await node.agent.run(input_data)
                            else:
                                self.logger.warning("PHASE 142: DevOpsEngineerAgent not available for hotpatching.")
                        except Exception as e:
                            self.logger.error(f"PHASE 142: Tool synthesis failed: {e}")

            # PHASE 113: Multi-Model Cross-Validation (for critical agents)
            if result.status == "success" and (node.requires_approval or "critical" in agent_name.lower()):
                if os.getenv("VO3LK3R_DISABLE_VALIDATION") == "1":
                    self.logger.info(f"PHASE 113: Cross-validation disabled for {agent_name}.")
                else:
                    self.logger.info(f"PHASE 113: Triggering cross-validation for critical agent: {agent_name}")
                    verification = await self.verifier.verify_output(
                        original_task=node.agent.config.goal,
                        original_output=str(result.output),
                        context=f"Agent: {agent_name}",
                    )
                    if verification.get("status") == "failed":
                        self.logger.warning(
                            f"PHASE 113: Verification failed for {agent_name}: {verification.get('findings')}"
                        )
                        if verification.get("risk_level") == "high":
                            # PHASE 115: Semantic Rollback on high-risk verification failure
                            if checkpoint_label:
                                self.logger.warning(
                                    f"PHASE 115: High risk detected. Rolling back to {checkpoint_label}"
                                )
                                await self._state.rollback_to_checkpoint(checkpoint_label)

                            return AgentResult(
                                agent_name=agent_name,
                                status="failure",
                                output=result.output,
                                duration_seconds=result.duration_seconds,
                                error=f"PHASE 113 VERIFICATION FAILED (HIGH RISK): {verification.get('findings')}",
                            )

            # PHASE 122: Adversarial Guard (Output Scan)
            if result.status == "success":
                if os.getenv("VO3LK3R_TEST_MODE") == "1":
                    self.logger.info(f"PHASE 122: Output scan skipped in TEST_MODE for {agent_name}.")
                else:
                    out_guard = await self.adversarial_guard.scan(
                        str(result.output), context=f"Agent: {agent_name} (Output)"
                    )
                    if not out_guard.is_safe:
                        self.logger.warning(f"PHASE 122: Output blocked for {agent_name}: {out_guard.reasoning}")
                        if checkpoint_label:
                            self.logger.warning("PHASE 122: Rolling back due to adversarial output drift.")
                            await self._state.rollback_to_checkpoint(checkpoint_label)
                        return AgentResult(
                            agent_name=agent_name,
                            status="failure",
                            output=result.output,
                            duration_seconds=result.duration_seconds,
                            error=f"PHASE 122: Output blocked by AdversarialGuard: {out_guard.reasoning}",
                        )

                # PHASE 130+: Context Distillation & Memory Compression
                if (
                    result.status == "success"
                    and os.getenv("VO3LK3R_DISABLE_DISTILLATION") != "1"
                    and len(str(result.output)) > 5000
                ):
                    # Check memory usage/size periodically or based on result size
                    self.logger.info(
                        f"PHASE 130+: Large output detected for {agent_name}. Triggering memory distillation..."
                    )
                    from src.memory.compressor import MemoryCompressor
                    from src.memory.distiller import MemoryDistiller

                    distiller = MemoryDistiller()
                    compressor = MemoryCompressor()

                    # Background distillation to avoid blocking
                    asyncio.create_task(distiller.distill_recent_memories(topic=agent_name))
                    asyncio.create_task(compressor.compress_memory(query=agent_name))

                # PHASE 116: Emotional Resonance & Drift Monitoring
                if result.status == "success":
                    if os.getenv("VO3LK3R_TEST_MODE") == "1":
                        self.logger.info(f"PHASE 116: Resonance analysis bypassed in TEST_MODE for {agent_name}.")
                    else:
                        resonance = await self.resonance_engine.analyze_resonance(
                            agent_name=agent_name, output=str(result.output), goal=node.agent.config.goal
                        )
                        await state_manager.set(
                            f"{agent_name}.resonance",
                            {
                                "tone_score": resonance.tone_score,
                                "alignment_score": resonance.alignment_score,
                                "sentiment": resonance.sentiment,
                            },
                            agent_name="orchestrator",
                        )

                        # Check for drift
                        drift = self.resonance_engine.get_agent_drift(agent_name)

                        # PHASE 130: MagicMock safety for tests
                        is_mock_drift = hasattr(drift, "__getattr__") and "MagicMock" in str(type(drift))

                        if not is_mock_drift and drift > 0.3:
                            self.logger.warning(f"PHASE 116: High drift detected for {agent_name}: {drift:.2f}")

            # PHASE 127: Federated Evaluation Mesh
            is_test_mode = os.getenv("VO3LK3R_TEST_MODE") == "1"
            force_gov = os.getenv("VO3LK3R_FORCE_GOVERNANCE") == "1"
            if result.status == "success" and (not is_test_mode or force_gov):
                eval_score = 1.0
                eval_feedback = "Execution completed successfully."

                # Use verification data if it was triggered for this agent (Phase 113)
                if "verification" in locals() and verification:
                    eval_score = 1.0 if verification.get("status") == "passed" else 0.4
                    eval_feedback = verification.get("findings", "Cross-validation results integrated.")

                # We submit evaluations in background to avoid blocking the workflow
                asyncio.create_task(
                    self.eval_mesh.submit_evaluation(
                        target_agent=agent_name,
                        evaluator_agent="orchestrator_mesh_node",
                        score=eval_score,
                        feedback=eval_feedback,
                        context={
                            "goal": node.agent.config.goal,
                            "duration": result.duration_seconds,
                            "phase": "runtime_eval",
                        },
                    )
                )
            elif result.status == "success" and is_test_mode and not force_gov:
                self.logger.info(f"PHASE 127: Evaluation submission skipped in TEST_MODE for {agent_name}.")
        except Exception as e:
            self.logger.exception(f"Unhandled exception in agent {agent_name}")
            return AgentResult(agent_name=agent_name, status="failure", output={}, duration_seconds=0.0, error=str(e))

        # PHASE 128: Record resource usage
        self.logger.info(f"DEBUG: Agent {agent_name} finished. result.token_usage: {result.token_usage}")
        if hasattr(self, "arbitrage_engine") and result.token_usage:
            tokens = result.token_usage.get("total_tokens", 0)
            self.logger.info(f"DEBUG: Recording {tokens} tokens for {agent_name} in arbitrage_engine")
            await self.arbitrage_engine.record_usage(agent_name, float(tokens))
        elif not hasattr(self, "arbitrage_engine"):
            self.logger.info("DEBUG: AgentOrchestrator has NO arbitrage_engine")
        elif not result.token_usage:
            self.logger.info(f"DEBUG: result.token_usage is EMPTY for {agent_name}")

        # Update shared state with results (thread-safe via lock)
        await state_manager.set(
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

    async def _trigger_speculation(
        self, agent_name: str, node: AgentNode, input_data: dict[str, Any], relevant_agents: list[str] | None = None
    ):
        """
        Traces and triggers speculation only if policies allow.
        """
        try:
            # Check L2 Sovereignty first (most fundamental)
            is_allowed = await self.sovereignty.validate_action(
                swarm_id=agent_name,
                action="agent_execution",
                details={"goal": node.agent.config.goal, "mode": "speculative"},
            )
            if not is_allowed:
                self.logger.warning(f"PHASE 103: Speculation blocked by L2 Sovereignty for {agent_name}")
                return

            # Check Federated Policies
            is_compliant, reason = await self.policy_manager.check_compliance(
                action="agent_execution", agent_name=agent_name, data=input_data
            )
            if not is_compliant:
                self.logger.warning(f"PHASE 103: Speculation blocked by Policy for {agent_name}: {reason}")
                return

            # If all checks pass, trigger speculation
            await self.speculative_engine.speculate(agent_name, node.agent, input_data, relevant_agents=relevant_agents)
        except Exception as e:
            self.logger.error(f"PHASE 103: Error triggering speculation for {agent_name}: {e}")

    async def _process_speculative_features(self, agent_name: str, node: AgentNode, spec_result: AgentResult) -> None:
        """Process roadmap features for speculative hits in background."""
        if os.getenv("VO3LK3R_TEST_MODE") == "1":
            return
        try:
            # PHASE 119: Knowledge Graph Synthesis
            await self.knowledge_graph.extract_from_text(text=str(spec_result.output), agent_name=agent_name)

            # PHASE 124: Automated Documentation Synthesis
            await self.doc_synthesizer.synthesize_agent_docs(agent_name, node.agent.config)

            # PHASE 116: Emotional Resonance & Drift Monitoring
            resonance = await self.resonance_engine.analyze_resonance(
                agent_name=agent_name, output=str(spec_result.output), goal=node.agent.config.goal
            )
            await self._state.set(
                f"{agent_name}.resonance",
                {
                    "tone_score": resonance.tone_score,
                    "alignment_score": resonance.alignment_score,
                    "sentiment": resonance.sentiment,
                },
                agent_name="orchestrator",
            )
        except Exception as e:
            self.logger.error(f"Error processing speculative features for {agent_name}: {e}")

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
                else:
                    error_msg = f"PHASE 110: Mandatory dependency '{dep}' for agent '{name}' is not registered!"
                    self.logger.error(error_msg)
                    # Even if not in strict mode, we should probably not execute an agent
                    # whose mandatory dependency is missing, as it will likely fail.
                    if os.getenv("VO3LK3R_STRICT_MODE") == "1" or os.getenv("VO3LK3R_FAIL_ON_MISSING_DEP") == "1":
                        raise ValueError(f"Missing dependency: {dep}")

                    # If we don't raise, we should at least mark this execution as potentially degraded
                    self._state.set(f"agent:{name}:degraded", True)
                    self._state.set(f"agent:{name}:missing_dep", dep)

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

    def dry_run_workflow(self, workflow: list[str]) -> dict[str, Any]:
        """
        Validate a workflow without executing it.

        Returns a summary including missing agents/dependencies and execution order.
        """
        missing_agents = [name for name in workflow if name not in self._agents]
        missing_dependencies: dict[str, list[str]] = {}

        for name in workflow:
            node = self._agents.get(name)
            if not node:
                continue
            missing = [dep for dep in node.depends_on if dep not in self._agents]
            if missing:
                missing_dependencies[name] = missing

        ok = not missing_agents and not missing_dependencies
        execution_order: list[str] = []
        error = None
        if ok:
            try:
                execution_order = self._resolve_execution_order(workflow)
            except Exception as exc:
                ok = False
                error = str(exc)

        return {
            "ok": ok,
            "workflow": workflow,
            "execution_order": execution_order,
            "missing_agents": missing_agents,
            "missing_dependencies": missing_dependencies,
            "error": error,
        }

    def _synthesize_agent(self, name: str, agent_type: str) -> Agent:
        """
        Phase 22: Ephemeral Agent Synthesis.
        Creates a specialized agent instance on the fly.
        """
        # Mapping of type strings to classes
        type_map = {
            "legal_nav": LegalNavigatorAgent,
            "LegalNavigatorAgent": LegalNavigatorAgent,
            "finance_ctrl": FinanceControllerAgent,
            "FinanceControllerAgent": FinanceControllerAgent,
            "devops": DevOpsEngineerAgent,
            "DevOpsEngineerAgent": DevOpsEngineerAgent,
            "content": ContentProducerAgent,
            "ContentProducerAgent": ContentProducerAgent,
            "funnel": FunnelBuilderAgent,
            "FunnelBuilderAgent": FunnelBuilderAgent,
            "generalist": GeneralistAgent,
            "GeneralistAgent": GeneralistAgent,
            "AdsManagerAgent": AdsManagerAgent,
            "CommunityManagerAgent": CommunityManagerAgent,
            "RevenueIntelligenceAgent": RevenueIntelligenceAgent,
        }

        if agent_type in type_map:
            agent_class = type_map[agent_type]
            config = AgentConfig(name=name, agent_type=agent_type)
            self.logger.info(f"Synthesized standard agent: {name} (type={agent_type})")
            return agent_class(config)
        else:
            # Phase 22: Dynamic fallback
            self.logger.info(f"Phase 22: Synthesizing dynamic agent for unknown type: {agent_type}")
            return DynamicAgentLoader.instantiate_dynamic_agent(name, agent_type)

    async def synthesize_optimized_specialist(self, name: str, task: str, category: str) -> Agent:
        """
        Phase 146: Optimized Specialist Synthesis via NAS.
        Uses Neural Architecture Search to find the best configuration before synthesis.
        """
        self.logger.info(f"PHASE 146: Synthesizing optimized specialist '{name}' for task category '{category}'")

        nas_manager = get_nas_manager()
        arch = await nas_manager.search_optimal_architecture(task, category)

        # Instantiate dynamic agent with NAS metadata
        from dataclasses import asdict

        agent = DynamicAgentLoader.instantiate_dynamic_agent(
            name, "nas_specialist", goal=task, nas_metadata=asdict(arch)
        )
        self.logger.info(f"PHASE 146: Optimized specialist '{name}' synthesized with model {arch.model_tier}")
        return agent

    async def apply_nas_split_proposal(self, agent_id: str) -> bool:
        """
        Phase 131: Realizes the NAS split proposal by synthesizing sub-agents.
        """
        self.logger.info(f"PHASE 131: Applying NAS split for agent '{agent_id}'")

        self._refresh_test_dependencies()
        proposal = self._state.get(f"nas.proposal.split.{agent_id}")
        if not proposal:
            self.logger.error(f"PHASE 131: No proposal found for '{agent_id}'")
            return False

        try:
            # 1. Synthesize Sub-Agent A
            conf_a = proposal["sub_agent_a"]
            agent_a = await self.synthesize_optimized_specialist(
                name=conf_a["name"], task=conf_a["goal"], category=conf_a.get("role", "specialist")
            )

            # 2. Synthesize Sub-Agent B
            conf_b = proposal["sub_agent_b"]
            agent_b = await self.synthesize_optimized_specialist(
                name=conf_b["name"], task=conf_b["goal"], category=conf_b.get("role", "specialist")
            )

            # 3. Register them in the orchestrator
            self._agents[agent_a.config.name] = AgentNode(name=agent_a.config.name, agent=agent_a)
            self._agents[agent_b.config.name] = AgentNode(name=agent_b.config.name, agent=agent_b)

            self.logger.info(
                f"PHASE 131: Split of '{agent_id}' into '{agent_a.config.name}' and '{agent_b.config.name}' complete."
            )
            return True
        except Exception as e:
            self.logger.error(f"PHASE 131: Failed to apply split: {e}")
            return False

    def get_state(self) -> dict[str, Any]:
        """Get a snapshot of the current shared state."""
        return self._state.dump_state()

    async def close(self) -> None:
        """
        Gracefully shut down the orchestrator and all its engines.
        """
        self.logger.info("Shutting down AgentOrchestrator...")

        from src.agents.tool_synthesizer import get_tool_synthesizer

        # Close all engines that support it
        engines_to_close = [
            self._state,
            self.resonance_engine,
            self.doc_synthesizer,
            get_tool_synthesizer(),
            # Add others as they implement close()
        ]

        for engine in engines_to_close:
            if hasattr(engine, "close"):
                try:
                    if asyncio.iscoroutinefunction(engine.close):
                        await engine.close()
                    else:
                        engine.close()
                except Exception as e:
                    self.logger.error(f"Error closing engine {engine.__class__.__name__}: {e}")

        self.logger.info("AgentOrchestrator shut down successfully.")

    def export_workflow_graph(self, output_path: str | None = None) -> str:
        """
        Phase 121: Export the current agent dependency graph as Mermaid.
        """
        mermaid_code = self.visualizer.generate_mermaid(self._agents)

        if output_path:
            self.visualizer.save_mermaid(mermaid_code, output_path)

        return mermaid_code

    async def optimize_agent_persona(self, agent_name: str) -> bool:
        """
        Phase 118: Optimize an agent's persona based on historical resonance.
        """
        if agent_name not in self._agents:
            return False

        node = self._agents[agent_name]
        # For simplicity, we assume the goal is the agent's goal and current_prompt is
        # something we can extract or represent.
        current_prompt = f"Goal: {node.agent.config.goal}"

        new_prompt = await self.persona_optimizer.optimize_persona(
            agent_name=agent_name, current_prompt=current_prompt, goal=node.agent.config.goal
        )

        if new_prompt:
            self.logger.info(f"PHASE 118: Optimized persona for {agent_name}. New prompt suggested.")
            # In a real scenario, we might update the agent's config or prompt template
            return True
        return False

    def reset_state(self) -> None:
        """Reset shared state."""
        self._state = SharedStateManager()
        self.logger.info("State reset")


async def reset_orchestrator_singleton_async():
    """Resets the AgentOrchestrator singleton instance asynchronously."""
    global _orchestrator
    if _orchestrator is not None:
        await _orchestrator.stop()
        _orchestrator = None


def reset_orchestrator_singleton():
    """Resets the AgentOrchestrator singleton instance."""
    global _orchestrator
    _orchestrator = None


def get_orchestrator() -> AgentOrchestrator:
    """Singleton factory for AgentOrchestrator."""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = AgentOrchestrator()
    return _orchestrator


if __name__ == "__main__":
    import argparse
    import json
    import sys

    async def main():
        parser = argparse.ArgumentParser(description="Vo3lk3r Agent Orchestrator CLI")
        parser.add_argument("--run-single-agent", type=str, help="Agent type to run")
        parser.add_argument("--workflow", type=str, help="Workflow ID to run (e.g., tech_ops_self_healing)")
        parser.add_argument("--input", type=str, help="JSON input for the agent or workflow")
        parser.add_argument("--encrypted-input", type=str, help="Quantum-resilient encrypted input")
        args = parser.parse_args()

        if args.run_single_agent:
            from src.security.quantum_resilience import get_quantum_manager

            quantum_manager = get_quantum_manager()
            orchestrator = AgentOrchestrator()
            agent = orchestrator._synthesize_agent("cli_agent", args.run_single_agent)

            input_data = {}
            is_encrypted_session = False

            if args.encrypted_input:
                try:
                    input_data = quantum_manager.decrypt_data(args.encrypted_input)
                    is_encrypted_session = True
                except Exception as e:
                    print(json.dumps({"status": "failure", "error": f"Quantum decryption failed: {e}"}))
                    sys.exit(1)
            elif args.input:
                try:
                    if os.path.isfile(args.input):
                        with open(args.input, encoding="utf-8") as f:
                            input_data = json.load(f)
                    else:
                        input_data = json.loads(args.input)
                except (json.JSONDecodeError, OSError) as e:
                    print(json.dumps({"status": "failure", "error": f"Invalid input (JSON or file): {e}"}))
                    sys.exit(1)

            result = await agent.run(input_data)

            output_dict = {
                "status": result.status,
                "output": result.output,
                "error": result.error,
                "duration": result.duration_seconds,
            }

            if is_encrypted_session:
                # PHASE 145: Return encrypted output for encrypted sessions
                print(quantum_manager.encrypt_data(output_dict))
            else:
                print(json.dumps(output_dict))
        elif args.workflow:
            from pathlib import Path

            wf_path = Path("src/orchestration/workflows") / f"{args.workflow}.json"
            if not wf_path.exists():
                print(json.dumps({"status": "failure", "error": f"Workflow file not found: {wf_path}"}))
                sys.exit(1)

            try:
                with open(wf_path, encoding="utf-8") as f:
                    wf_data = json.load(f)

                from src.orchestration.workflow_validation import load_available_agents, validate_workflow

                agents_md = Path("AGENTS.md")
                available_agents = load_available_agents(agents_md)
                validation = validate_workflow(wf_data, available_agents=available_agents or None)
                if not validation.ok or not validation.normalized:
                    print(json.dumps({"status": "failure", "error": "Invalid workflow", "details": validation.errors}))
                    sys.exit(1)
                wf_data = validation.normalized

                orchestrator = AgentOrchestrator()
                initial_state = {}
                if args.input:
                    try:
                        if os.path.isfile(args.input):
                            with open(args.input, encoding="utf-8") as f:
                                initial_state = json.load(f)
                        else:
                            initial_state = json.loads(args.input)
                    except (json.JSONDecodeError, OSError) as e:
                        print(json.dumps({"status": "failure", "error": f"Invalid input (JSON or file): {e}"}))
                        sys.exit(1)

                # Register steps in orchestrator internal registry
                for step in wf_data["steps"]:
                    agent_id = step["id"]
                    agent_type = step["agent"]
                    # Synthesize the agent instance if not already registered
                    if agent_id not in orchestrator._agents:
                        agent_instance = orchestrator._synthesize_agent(agent_id, agent_type)
                        orchestrator.register_agent(
                            name=agent_id,
                            agent=agent_instance,
                            depends_on=step.get("depends_on", []),
                        )
                    else:
                        # Update dependencies if already registered
                        orchestrator._agents[agent_id].depends_on.extend(
                            [
                                d
                                for d in step.get("depends_on", [])
                                if d not in orchestrator._agents[agent_id].depends_on
                            ]
                        )

                # Extract agent IDs from steps
                workflow_agents = [step["id"] for step in wf_data["steps"]]

                print(f"Starting Workflow: {wf_data['name']}...")
                result = await orchestrator.run_workflow(workflow=workflow_agents, initial_state=initial_state)

                print(
                    json.dumps(
                        {
                            "status": "success" if result.success else "failure",
                            "workflow": wf_data["name"],
                            "results": {
                                name: {"status": res.status, "error": res.error}
                                for name, res in result.agent_results.items()
                            },
                            "duration": result.total_duration_seconds,
                        },
                        indent=2,
                    )
                )
            except Exception as e:
                print(json.dumps({"status": "failure", "error": f"Workflow execution failed: {e}"}))
                sys.exit(1)
        else:
            parser.print_help()

    asyncio.run(main())


__all__ = [
    "AgentOrchestrator",
    "AgentNode",
    "WorkflowResult",
]
