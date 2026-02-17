"""
Simulation Runner - Temporal state-forking and speculative execution.

Enables:
- Parallel "what-if" scenarios
- Safe workflow testing without side-effects on main state
- Speculative reality checks for agents
"""

from __future__ import annotations

import time
from contextlib import suppress
from typing import TYPE_CHECKING, Any

from src.logging_config import get_logger
from src.shared_state import InMemoryBackend, SharedStateManager

if TYPE_CHECKING:
    from src.agent_orchestrator import AgentOrchestrator, WorkflowResult

logger = get_logger(__name__)


class SimulationRunner:
    """
    Handles temporal state-forking for speculative execution.
    """

    def __init__(self, main_orchestrator: AgentOrchestrator | None = None) -> None:
        self.main_orchestrator = main_orchestrator
        self.logger = get_logger(f"{__name__}.SimulationRunner")

    async def fork_state(self, source_state_manager: SharedStateManager | None = None) -> SharedStateManager:
        """
        Creates a forked SharedStateManager initialized with the current state.
        The forked manager uses an InMemoryBackend WITHOUT file persistence.
        """
        main_state = {}
        try:
            shared_state = source_state_manager
            if shared_state is None and self.main_orchestrator:
                shared_state = getattr(self.main_orchestrator, "shared_state", None)

            backend = getattr(shared_state, "backend", None)
            if backend is not None and hasattr(backend, "dump"):
                dumped = backend.dump()
                if isinstance(dumped, dict):
                    main_state = dumped
        except Exception:
            main_state = {}

        # Create a temporary backend with no state file
        forked_backend = InMemoryBackend(initial_state=main_state, state_file=None)

        # Create a new SharedStateManager with this backend
        forked_manager = SharedStateManager(backend=forked_backend)

        self.logger.info("PHASE 131: State forked for speculative execution.")
        return forked_manager

    async def run_speculative_action(
        self, action_fn: callable, source_state_manager: SharedStateManager | None = None, **kwargs
    ) -> Any:
        """
        Runs a generic async action in a forked state environment.
        """
        forked_state = await self.fork_state(source_state_manager)
        try:
            # We might need to pass the forked state to the action_fn
            # This depends on how the action_fn is implemented.
            # For tools, they usually use the global state singleton.
            # We can temporarily mock the global state if needed,
            # but that's risky. Better to pass it explicitly.
            return await action_fn(state_manager=forked_state, **kwargs)
        finally:
            with suppress(Exception):
                await forked_state.close()

    async def run_speculative_workflow(
        self,
        workflow: list[str],
        initial_state: dict[str, Any] | None = None,
        context_carrier: dict[str, str] | None = None,
    ) -> WorkflowResult:
        """
        Runs a workflow in a forked state environment.
        """
        start_time = time.time()
        forked_state = await self.fork_state()

        workflow = workflow if isinstance(workflow, list) else []
        initial_state = initial_state if isinstance(initial_state, dict) else None
        context_carrier = context_carrier if isinstance(context_carrier, dict) else None
        self.logger.info(f"PHASE 131: Starting speculative workflow for: {workflow}")

        try:
            result = await self.main_orchestrator.run_workflow(
                workflow=workflow,
                initial_state=initial_state,
                context_carrier=context_carrier,
                use_state_manager=forked_state,
            )

            duration = time.time() - start_time
            success = bool(getattr(result, "success", False))
            self.logger.info(f"PHASE 131: Speculative workflow completed in {duration:.2f}s. Success: {success}")
            return result
        finally:
            # Clean up forked state
            with suppress(Exception):
                await forked_state.close()

    async def run_stress_test(self, scenario: str, action_fn: callable, **kwargs) -> dict[str, Any]:
        """
        PHASE 28: Runs a stress-test scenario (e.g., backend failure).
        """
        self.logger.warning(f"PHASE 28: Starting stress-test scenario: {scenario}")

        # 1. Fork state
        forked_state = await self.fork_state()

        # 2. Apply scenario "damage"
        if scenario == "backend_failure":
            # Simulate backend failure by setting it to None or a broken object
            forked_state.backend = None
            self.logger.info("PHASE 28: Backend failure simulated (backend set to None).")

        results = {"scenario": scenario, "success": False}

        try:
            # 3. Run action and check for graceful degradation
            res = await action_fn(state_manager=forked_state, **kwargs)
            results["success"] = True
            results["output"] = res
            self.logger.info(f"PHASE 28: Stress-test '{scenario}' completed. System remained functional.")
        except Exception as e:
            results["error"] = str(e)
            self.logger.error(f"PHASE 28: Stress-test '{scenario}' failed. System crashed: {e}")
        finally:
            with suppress(Exception):
                await forked_state.close()

        return results


def get_simulation_runner(orchestrator: AgentOrchestrator) -> SimulationRunner:
    """Factory function for SimulationRunner."""
    return SimulationRunner(orchestrator)
