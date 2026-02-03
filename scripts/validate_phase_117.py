import asyncio
import logging
import os
import random
import sys

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.governance.resource_scaler import get_resource_scaler

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("ValidatePhase117")


async def validate_resource_scaler():
    print("\n--- Phase 117: Advanced Resource Scaler Validation ---")
    scaler = get_resource_scaler()
    resource_id = "test_db_01"

    # 1. Baseline Phase (Stable Metrics)
    print("\n[Step 1] Recording baseline metrics (10 samples)...")
    for i in range(10):
        # Stable latency (~50ms) and usage (~10 req/s)
        scaler.record_metrics(
            resource_id=resource_id,
            usage_count=10 + random.randint(-2, 2),
            latency_ms=50.0 + random.uniform(-5, 5),
            errors=0,
        )

    plan = scaler.predict_scaling_needs(resource_id)
    if plan:
        print(f"❌ FAILED: Unexpected scaling plan during baseline: {plan['reason']}")
    else:
        print("✅ SUCCESS: No scaling needed during baseline.")

    # 2. Trend Phase (Slowly Rising Usage)
    print("\n[Step 2] Recording rising usage trend (Slope Analysis)...")
    for i in range(10):
        # Usage rising from 10 to 30
        scaler.record_metrics(
            resource_id=resource_id, usage_count=10 + (i * 2), latency_ms=55.0 + random.uniform(-5, 5), errors=0
        )

        plan = scaler.predict_scaling_needs(resource_id)
        if plan and "Predictive scaling: Usage rising" in plan["reason"]:
            print(f"✅ SUCCESS: Detected rising trend at step {i + 1}. Reason: {plan['reason']}")
            await scaler.apply_scaling(plan)
            break
    else:
        print("❌ FAILED: Did not detect rising usage trend.")

    # 3. Anomaly Phase (Sudden Latency Spike)
    print("\n[Step 3] Recording sudden latency spike (Z-Score Analysis)...")
    # Reset for clean test
    scaler.metrics_history[resource_id] = scaler.metrics_history[resource_id][-10:]

    # Stable samples
    for i in range(5):
        scaler.record_metrics(resource_id, 10, 50.0)

    # Sudden Spike
    scaler.record_metrics(resource_id, 10, 500.0)  # 10x spike

    plan = scaler.predict_scaling_needs(resource_id)
    if plan and "Latency anomaly detected" in plan["reason"]:
        print(f"✅ SUCCESS: Detected latency anomaly. Reason: {plan['reason']}")
        await scaler.apply_scaling(plan)
    else:
        print(f"❌ FAILED: Did not detect sudden latency spike. Plan: {plan}")

    # 4. Sustained High Latency (EWMA)
    print("\n[Step 4] Recording sustained high latency (EWMA Analysis)...")
    for i in range(5):
        scaler.record_metrics(resource_id, 10, 250.0)  # Sustained above 200ms threshold

    plan = scaler.predict_scaling_needs(resource_id)
    if plan and "EWMA Latency high" in plan["reason"]:
        print(f"✅ SUCCESS: Detected sustained high latency via EWMA. Reason: {plan['reason']}")
        await scaler.apply_scaling(plan)
    else:
        print(f"❌ FAILED: Did not detect sustained high latency. Plan: {plan}")

    print("\n--- Validation Complete ---")


if __name__ == "__main__":
    asyncio.run(validate_resource_scaler())
