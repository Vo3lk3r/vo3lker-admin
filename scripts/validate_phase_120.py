import asyncio
import logging
import os
import sys

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.agents.economic_governance import get_economic_engine
from src.governance.budget_auditor import get_budget_auditor

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("ValidatePhase120")


async def validate_budget_auditing():
    print("\n--- Phase 120: Self-Auditing Budget Validation ---")
    auditor = get_budget_auditor()
    engine = get_economic_engine()

    # Increase global cap for test
    engine.global_cap = 5000.0

    swarm_id = "audit_test_swarm"
    await engine.allocate_budget(swarm_id, 1000.0)

    # 1. Successful Transaction
    print("\n[Step 1] Verifying valid transaction...")
    approved = await auditor.verify_transaction(swarm_id, 200.0)
    if approved:
        print("✅ SUCCESS: Transaction for 200.0 approved.")
        await engine.record_transaction(swarm_id, 200.0)
    else:
        print("❌ FAILED: Valid transaction rejected.")

    # 2. Overspend Attempt
    print("\n[Step 2] Verifying overspend transaction...")
    approved = await auditor.verify_transaction(swarm_id, 900.0)
    if not approved:
        print("✅ SUCCESS: Overspend transaction (900.0) rejected.")
    else:
        print("❌ FAILED: Overspend transaction approved.")

    # 3. Global Cap Breach
    print("\n[Step 3] Verifying global cap breach...")
    # Set a very low global cap for testing
    old_cap = engine.global_cap
    engine.global_cap = 500.0

    approved = await auditor.verify_transaction(swarm_id, 400.0)  # Total would be 200 + 400 = 600 > 500
    if not approved:
        print("✅ SUCCESS: Global cap breach rejected.")
    else:
        print("❌ FAILED: Global cap breach approved.")

    engine.global_cap = old_cap  # Restore

    # 4. Full Audit
    print("\n[Step 4] Running full autonomous audit...")
    # Force an anomaly for the audit by direct budget manipulation (bypass record_transaction check)
    engine.budgets[swarm_id].spent += 1500.0  # Total spent 1700 > 1000 allocated

    result = await auditor.run_audit()
    if not result.is_valid and any("exceeded budget" in a for a in result.anomalies):
        print("✅ SUCCESS: Audit detected overspend anomaly.")
        print(f"Anomalies found: {result.anomalies}")
    else:
        print("❌ FAILED: Audit did not detect budget breach.")

    print("\n--- Validation Complete ---")


if __name__ == "__main__":
    asyncio.run(validate_budget_auditing())
