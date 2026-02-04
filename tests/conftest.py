import pytest

from src.agent_orchestrator import reset_orchestrator_singleton_async
from src.agents.autonomous_tool_manager import (
    reset_autonomous_tool_manager_singleton_async,
)
from src.agents.economic_governance import reset_economic_engine_singleton
from src.agents.neural_sync import reset_neural_sync_engine_singleton
from src.agents.resource_trading import reset_market_engine_singleton
from src.agents.service_discovery import reset_service_discovery_engine_singleton
from src.agents.sub_swarm_manager import reset_sub_swarm_manager_singleton
from src.cost_control import reset_token_budget_singleton
from src.governance.black_box import reset_black_box_singleton
from src.governance.budget_auditor import reset_budget_auditor_singleton
from src.governance.conflict_resolver import reset_conflict_resolver_singleton
from src.governance.emotional_resonance import (
    reset_resonance_engine_singleton_async,
)
from src.governance.eval_mesh import reset_eval_mesh_singleton
from src.governance.omega_interlock import reset_interlock_singleton
from src.governance.policy_manager import reset_policy_manager_singleton
from src.llm_client import reset_llm_client_singleton_async
from src.memory.manager import reset_memory_manager_singleton
from src.meta_intelligence import reset_meta_synthesizer_singleton
from src.shared_state import reset_shared_state_singleton_async
from src.sovereignty_engine import reset_sovereignty_engine


@pytest.fixture(autouse=True)
async def reset_singletons():
    """
    Reset all singletons before and after each test to ensure fresh state
    and avoid 'Event Loop is closed' errors with asyncio.Lock.
    """

    async def _do_reset():
        await reset_llm_client_singleton_async()
        reset_interlock_singleton()
        reset_policy_manager_singleton()
        reset_budget_auditor_singleton()
        reset_token_budget_singleton()
        reset_eval_mesh_singleton()
        await reset_shared_state_singleton_async()
        reset_memory_manager_singleton()
        reset_sovereignty_engine()
        reset_neural_sync_engine_singleton()
        reset_sub_swarm_manager_singleton()
        reset_conflict_resolver_singleton()
        reset_economic_engine_singleton()
        reset_market_engine_singleton()
        reset_service_discovery_engine_singleton()
        await reset_autonomous_tool_manager_singleton_async()
        await reset_resonance_engine_singleton_async()
        reset_meta_synthesizer_singleton()
        reset_black_box_singleton()
        await reset_orchestrator_singleton_async()

    await _do_reset()
    yield
    await _do_reset()
