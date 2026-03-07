"""
Agent Dispatcher - Routes requests to the correct agent via meta-governor classification.

Bridges the meta-governor classification/routing layer with concrete agent
implementations so that callers can "operate AI agents" with a single call.

Usage::

    dispatcher = AgentDispatcher()
    result = await dispatcher.dispatch({
        "case_id": "CASE-001",
        "request": "Jobcenter Widerspruch einlegen, Frist 2 Wochen",
        "flags": {"deadline_present": True},
    })
    print(result.category, result.workflow_result.success)
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from src.agent_orchestrator import AgentOrchestrator, WorkflowResult
from src.agents.base import Agent, AgentConfig
from src.agents.implementations import (
    ContentProducerAgent,
    DevOpsEngineerAgent,
    FinanceControllerAgent,
    FunnelBuilderAgent,
    GeneralistAgent,
    LegalNavigatorAgent,
)
from src.logging_config import get_logger
from src.meta_governor_runner import classify, compute_risk, load_yaml_like, route, should_gate

logger = get_logger(__name__)

# Registry maps meta-governor route names → agent classes
AGENT_REGISTRY: dict[str, type[Agent]] = {
    "LEGAL_NAVIGATOR": LegalNavigatorAgent,
    "FINANCE_CONTROLLER": FinanceControllerAgent,
    "DEVOPS_ENGINEER": DevOpsEngineerAgent,
    "CONTENT_PRODUCER": ContentProducerAgent,
    "FUNNEL_BUILDER": FunnelBuilderAgent,
    "GENERALIST": GeneralistAgent,
}

_DEFAULT_CONFIG_PATH = Path(__file__).parents[2] / "meta_governor_config.yaml"


def _load_config(config_path: Path | None) -> dict[str, Any]:
    path = config_path or _DEFAULT_CONFIG_PATH
    if path.exists():
        return load_yaml_like(path)
    return {}


@dataclass
class DispatchResult:
    """Result from a dispatcher run."""

    case_id: str
    """Case identifier from the request."""

    category: str
    """Classified category (e.g., 'BEHOERDEN', 'TECH')."""

    agents_run: list[str]
    """Logical agent names that were invoked."""

    gate_required: bool
    """Whether the meta-governor required a human review gate."""

    gate_reasons: list[str]
    """Reasons the gate was triggered (empty when gate_required is False)."""

    workflow_result: WorkflowResult
    """Full orchestrator result including per-agent outcomes."""

    classification: dict[str, Any] = field(default_factory=dict)
    """Raw classification output from the meta-governor."""


class AgentDispatcher:
    """
    Dispatch an incoming request to the correct agent(s).

    Steps performed on each :meth:`dispatch` call:

    1. **Classify** – determine ``category`` (BEHOERDEN, TECH, …) and
       ``confidence`` via :func:`~src.meta_governor_runner.classify`.
    2. **Risk + gate** – compute risk scores and decide whether a human gate
       is required via :func:`~src.meta_governor_runner.should_gate`.
    3. **Route** – look up which logical agent names handle the category.
    4. **Instantiate** – resolve each name against :data:`AGENT_REGISTRY` and
       create an :class:`~src.agents.base.Agent` instance.
    5. **Orchestrate** – run agents through :class:`~src.agent_orchestrator.AgentOrchestrator`
       and return the :class:`DispatchResult`.

    Args:
        config_path: Optional path to ``meta_governor_config.yaml``.
            Defaults to the repo-level ``meta_governor_config.yaml``.
        max_workers: Maximum parallel agents in the orchestrator.
    """

    def __init__(
        self,
        config_path: Path | None = None,
        max_workers: int = 4,
    ) -> None:
        self._config = _load_config(config_path)
        self._max_workers = max_workers

    async def dispatch(self, request: dict[str, Any]) -> DispatchResult:
        """
        Classify *request* and run the appropriate agent(s).

        Args:
            request: Must contain at least ``case_id`` and ``request`` keys.
                Optional keys: ``context``, ``flags``, ``assets``.

        Returns:
            :class:`DispatchResult` with the workflow outcome.

        Raises:
            ValueError: If ``case_id`` or ``request`` keys are missing.
        """
        if "case_id" not in request:
            raise ValueError("request dict must contain 'case_id'")
        if "request" not in request:
            raise ValueError("request dict must contain 'request'")

        case_id: str = request["case_id"]

        # 1. Classify
        cls = classify(request)
        category: str = cls["category"]
        confidence: float = cls["confidence"]
        logger.info(f"Classified case={case_id} as category={category} confidence={confidence:.2f}")

        # 2. Risk + gate
        risk = compute_risk(request, category)
        gate, gate_reasons, _ = should_gate(category, confidence, risk, request, self._config)
        if gate:
            logger.warning(f"Gate required for case={case_id}: {gate_reasons}")

        # 3. Route → logical agent names
        routing = route(category, self._config, gate_required=gate)
        agent_names: list[str] = routing["primary_agents"]
        logger.info(f"Routing case={case_id} to agents={agent_names}")

        # 4. Instantiate agents from registry
        orchestrator = AgentOrchestrator(max_workers=self._max_workers)
        resolved_names: list[str] = []
        for name in agent_names:
            if name in AGENT_REGISTRY:
                agent_cls = AGENT_REGISTRY[name]
            else:
                logger.warning(f"Unknown agent '{name}' – falling back to GeneralistAgent")
                agent_cls = GeneralistAgent
            config = AgentConfig(name=name, agent_type=name.lower())
            agent = agent_cls(config)
            orchestrator.register_agent(name, agent)
            resolved_names.append(name)

        # 5. Run via orchestrator
        workflow_result = await orchestrator.run_workflow(
            workflow=resolved_names,
            initial_state={**request, "category": category, "risk": risk},
        )

        return DispatchResult(
            case_id=case_id,
            category=category,
            agents_run=resolved_names,
            gate_required=gate,
            gate_reasons=gate_reasons,
            workflow_result=workflow_result,
            classification=cls,
        )


def dispatch_sync(request: dict[str, Any], config_path: Path | None = None) -> DispatchResult:
    """
    Synchronous wrapper around :class:`AgentDispatcher`.

    Useful for scripts or CLI tools that are not already running inside an
    asyncio event loop.

    Args:
        request: Same shape as :meth:`AgentDispatcher.dispatch`.
        config_path: Optional path to ``meta_governor_config.yaml``.

    Returns:
        :class:`DispatchResult`
    """
    dispatcher = AgentDispatcher(config_path=config_path)
    return asyncio.run(dispatcher.dispatch(request))


__all__ = [
    "AGENT_REGISTRY",
    "AgentDispatcher",
    "DispatchResult",
    "dispatch_sync",
]
