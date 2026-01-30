import asyncio
import logging

from src.governance.manifests import ManifestType, get_governance_monitor, get_manifest_manager
from src.prompts import render

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_manifest_governance():
    print("--- Starting Manifest Governance Test ---")

    manager = get_manifest_manager()
    monitor = get_governance_monitor()

    # 1. Test Manifest Loading and Policy Aggregation
    print("\n1. Testing Policy Aggregation:")
    eth_policies = manager.get_policies_by_type(ManifestType.ETHICAL_ALIGNMENT)
    print(f"Ethical Policies: {eth_policies}")
    assert eth_policies.get("transparency_required") is True

    # 2. Test Prompt Rendering with Manifest Injection
    print("\n2. Testing Prompt Rendering with Injection:")
    rendered = render("governance_controlled_agent", task="Analyze financial data")
    print(f"Rendered Prompt:\n{rendered}")

    # Check if values were injected
    assert "True" in rendered  # transparency_required
    assert "0.1" in rendered  # alignment_drift_max
    assert "technical_analytical" in rendered  # tonal_alignment

    # 3. Test Governance Monitoring (Compliance Check)
    print("\n3. Testing Governance Monitoring:")

    # Case: Healthy System
    metrics_ok = {"p95_latency": 30.0, "total_joules": 2000, "alignment_drift": 0.05}
    report_ok = await monitor.check_compliance(metrics_ok)
    print(f"Healthy Report Status: {report_ok['status']}")
    assert report_ok["status"] == "OK"

    # Case: Violated System
    metrics_fail = {
        "p95_latency": 80.0,  # Exceeds threshold
        "total_joules": 6000,  # Exceeds limit
        "alignment_drift": 0.15,  # Exceeds max
    }
    report_fail = await monitor.check_compliance(metrics_fail)
    print(f"Violated Report Status: {report_fail['status']}")
    print(f"Violations: {report_fail['violations']}")
    assert report_fail["status"] == "ERROR"
    assert len(report_fail["violations"]) == 3

    # 4. Test Policy Update and Persistence
    print("\n4. Testing Policy Update:")
    manager.update_policy("ethical_guardrails_v1", "alignment_drift_max", 0.05)

    # Verify update in memory
    updated_eth = manager.get_policies_by_type(ManifestType.ETHICAL_ALIGNMENT)
    print(f"Updated Alignment Drift Max: {updated_eth['alignment_drift_max']}")
    assert updated_eth["alignment_drift_max"] == 0.05

    # Verify re-rendering
    rendered_updated = render("governance_controlled_agent", task="Analyze financial data")
    assert "0.05" in rendered_updated
    print("Re-rendered with updated policy successfully.")

    print("\n--- Manifest Governance Test Completed Successfully ---")


if __name__ == "__main__":
    asyncio.run(test_manifest_governance())
