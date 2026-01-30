import asyncio

from src.analytics.trace_manager import trace_manager
from src.governance.conflict_resolver import get_conflict_resolver
from src.logging_config import get_logger

logger = get_logger(__name__)


async def test_conflict_resolution():
    logger.info("Starting Phase 160: ConflictResolver Test...")

    resolver = get_conflict_resolver()

    # 1. Mock some traces with reasoning
    trace_manager.start_trace("agent_a", {"task": "instance selection"})
    trace_manager.add_step(
        "llm_call", {"prompt_preview": "Agent A reasoning: Budget is limited, so we should use a smaller instance."}
    )

    trace_manager.start_trace("agent_b", {"task": "instance selection"})
    trace_manager.add_step(
        "llm_call",
        {"prompt_preview": "Agent B reasoning: High traffic expected, we need a larger instance for stability."},
    )

    # 2. Detect a conflict
    key = "instance_type"
    val_a = "t3.small"
    val_b = "t3.large"

    logger.info(f"Detecting conflict on '{key}': {val_a} vs {val_b}")
    conflict = await resolver.detect_conflict(key, "agent_a", val_a, "agent_b", val_b)

    assert conflict is not None
    assert conflict.key == key
    assert "agent_a" in conflict.agents
    assert "agent_b" in conflict.agents

    # 3. Resolve the conflict
    logger.info("Resolving conflict...")
    resolved_val = await resolver.resolve_conflict(conflict.id)

    assert resolved_val is not None
    logger.info(f"Resolved value: {resolved_val}")

    # 4. Verify in shared state
    from src.shared_state import get_shared_state_manager

    state = get_shared_state_manager()
    state_val = state.get(key)
    assert state_val == resolved_val

    logger.info("PHASE 160: ConflictResolver Test PASSED!")


if __name__ == "__main__":
    asyncio.run(test_conflict_resolution())
