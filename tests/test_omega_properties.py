import asyncio

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from src.governance.omega_interlock import OmegaInterlock, reset_interlock_singleton
from src.shared_state import reset_shared_state_singleton_async

# Strategy for realistic float metrics (0.0 to 1.5 to cover normal and threshold-exceeded ranges)
metrics_st = st.floats(min_value=0.0, max_value=1.5, allow_nan=False, allow_infinity=False)


@settings(max_examples=25, suppress_health_check=[HealthCheck.too_slow])
@given(drift=metrics_st, budget=metrics_st, adv=metrics_st)
def test_omega_interlock_properties_stateless(drift, budget, adv):
    """Stateless property check for threshold logic using Hypothesis."""

    # Run async logic in a fresh loop
    async def _test():
        # Reset singletons inside the loop so their locks bind to THIS loop
        await reset_shared_state_singleton_async()
        reset_interlock_singleton()

        interlock = OmegaInterlock()
        await interlock.update_safety(drift, budget, adv)

        is_locked = interlock.is_locked()

        # Derived truth from known thresholds
        # Note: We must read thresholds from the instance as they vary by mode (TEST_MODE)
        threshold_violated = (
            drift > interlock.DRIFT_THRESHOLD
            or budget > interlock.BUDGET_THRESHOLD
            or adv > interlock.ADVERSARIAL_THRESHOLD
        )

        # Property: Locked IFF Threshold Violated
        assert is_locked == threshold_violated, f"Lock state mismatch. Local={is_locked}, Calc={threshold_violated}"

    asyncio.run(_test())
