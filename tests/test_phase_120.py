import asyncio
import os
import sys

import pytest

# Ensure project root is in path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.agents.economic_governance import get_economic_engine
from src.governance.budget_auditor import get_budget_auditor
from src.shared_state import get_shared_state_manager


@pytest.mark.asyncio
async def test_phase_120():
    print("--- Testing Phase 120: Self-Auditing Smart Contracts for Budgets ---")

    economic = get_economic_engine()
    auditor = get_budget_auditor()
    state = get_shared_state_manager()

    swarm_id = "test_auditor_swarm"

    # 1. Setup a healthy budget
    print("\nSetting up healthy budget...")
    await economic.allocate_budget(swarm_id, 100.0)
    await economic.record_transaction(swarm_id, 25.0)

    # 2. Run Audit
    print("Running audit (expecting VALID)...")
    result = await auditor.run_audit()
    print(f"Audit Valid: {result.is_valid}")
    print(f"Total Spent: {result.total_spent}")
    print(f"Anomalies: {result.anomalies}")

    assert result.is_valid

    # 3. Trigger an inconsistency (Manual State Manipulation)
    print("\nSimulating state inconsistency...")
    await state.set(f"economic:budget:{swarm_id}", {"total": 100.0, "spent": 10.0})  # Should be 25.0

    print("Running audit (expecting anomaly)...")
    result = await auditor.run_audit()
    print(f"Audit Valid: {result.is_valid}")
    print(f"Anomalies: {result.anomalies}")

    # Note: Consistency errors currently don't mark the whole audit as invalid, just warning
    assert any("Inconsistency" in a for a in result.anomalies)

    # 4. Trigger a budget breach (if possible, though engine blocks it)
    # We manually set the spent value in the engine to bypass protection for testing
    print("\nSimulating budget breach...")
    economic.budgets[swarm_id].spent = 150.0

    print("Running audit (expecting INVALID)...")
    result = await auditor.run_audit()
    print(f"Audit Valid: {result.is_valid}")
    print(f"Anomalies: {result.anomalies}")

    assert not result.is_valid
    assert any("exceeded budget" in a for a in result.anomalies)

    print("\nPHASE 120: Budget Auditor test successful.")


if __name__ == "__main__":
    asyncio.run(test_phase_120())
