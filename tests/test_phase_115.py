import pytest

from src.shared_state import get_shared_state_manager


@pytest.mark.asyncio
async def test_phase_115_checkpoints_and_rollback():
    manager = get_shared_state_manager()
    manager.backend.clear()
    manager._history.clear()
    manager._checkpoints.clear()
    manager._version = 0

    # 1. Set some initial state
    await manager.set("user.name", "Alice", agent_name="AgentA")
    await manager.set("user.age", 30, agent_name="AgentA")

    # 2. Create a checkpoint
    checkpoint_label = await manager.set_checkpoint("stable_base", agent_name="AgentA")
    assert checkpoint_label == "stable_base"
    assert manager.get("user.name") == "Alice"

    # 3. Mutate state
    await manager.set("user.name", "Bob", agent_name="AgentB")
    await manager.set("user.age", 35, agent_name="AgentB")
    assert manager.get("user.name") == "Bob"

    # 4. Rollback to checkpoint
    success = await manager.rollback_to_checkpoint("stable_base")
    assert success is True

    # State should be back to Alice
    assert manager.get("user.name") == "Alice"
    assert manager.get("user.age") == 30

    # Version should have incremented
    assert manager.get_version() > 2


@pytest.mark.asyncio
async def test_phase_115_semantic_rollback():
    manager = get_shared_state_manager()
    manager.backend.clear()
    manager._history.clear()
    manager._version = 0

    # Create history with different values
    await manager.set("task.status", "pending")
    await manager.set("task.status", "in_progress")
    await manager.set("task.progress", 50)
    await manager.set("task.status", "failed")

    # We want to rollback to the last state where task.status was "in_progress"
    def is_in_progress(state):
        return state.get("task", {}).get("status") == "in_progress"

    success = await manager.semantic_rollback(is_in_progress)
    assert success is True
    assert manager.get("task.status") == "in_progress"
    assert manager.get("task.progress") == 50  # It should also have the other values from that version


@pytest.mark.asyncio
async def test_phase_115_checkpoint_persistence():
    manager = get_shared_state_manager()
    manager.backend.clear()
    manager._history.clear()
    manager._checkpoints.clear()
    manager._version = 0

    await manager.set("test.key", "value1")
    await manager.set_checkpoint("persist_me")

    # Create snapshot
    snap_id = await manager.create_snapshot("test_checkpoint_snap")

    # Clear local checkpoints
    manager._checkpoints.clear()
    assert "persist_me" not in manager._checkpoints

    # Restore snapshot
    success = await manager.restore_snapshot(snap_id)
    assert success is True
    assert "persist_me" in manager._checkpoints
    assert manager._checkpoints["persist_me"].version == 1
