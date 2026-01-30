import pytest

from src.governance.eval_mesh import reset_eval_mesh_singleton
from src.governance.omega_interlock import reset_interlock_singleton
from src.memory.manager import reset_memory_manager_singleton
from src.shared_state import reset_shared_state_singleton


@pytest.fixture(autouse=True)
def reset_singletons():
    """
    Reset all singletons before each test to ensure fresh state
    and avoid 'Event Loop is closed' errors with asyncio.Lock.
    """
    reset_interlock_singleton()
    reset_eval_mesh_singleton()
    reset_shared_state_singleton()
    reset_memory_manager_singleton()
