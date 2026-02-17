import asyncio
import sys
import time
from pathlib import Path

import pytest

# Add project root to sys.path
repo_root = Path(__file__).parent.parent
sys.path.append(str(repo_root))

from src.governance.resource_scaler import get_resource_scaler  # noqa: E402
from src.shared_state import SharedStateManager  # noqa: E402


@pytest.mark.asyncio
async def test_phase_117():
    print("--- Testing Phase 117: Predictive Resource Scaling for DBs ---")

    scaler = get_resource_scaler()
    state = SharedStateManager()

    resource_id = f"state_db_{state.backend.__class__.__name__}"

    # 1. Record some baseline metrics (normal usage)
    print("Recording baseline metrics...")
    for _ in range(5):
        await state.set("test.key", "value")
        state.get("test.key")
        time.sleep(0.1)

    prediction = scaler.predict_scaling_needs(resource_id)
    print(f"Baseline prediction: {prediction}")

    # 2. Simulate high latency to trigger scaling
    print("\nSimulating high latency...")
    for _ in range(5):
        # Manually inject high latency metrics
        scaler.record_metrics(resource_id, usage_count=1, latency_ms=500)

    prediction = scaler.predict_scaling_needs(resource_id)
    print(f"High latency prediction: {prediction}")

    if prediction and prediction["action"] == "scale_up":
        print("\nSUCCESS: ResourceScaler correctly predicted scaling need due to high latency.")
        await scaler.apply_scaling(prediction)
    else:
        print("\nFAILED: ResourceScaler did not predict scaling as expected.")

    # 3. Simulate usage spike
    print("\nSimulating usage spike...")
    # Baseline was ~2 requests per snapshot (1 set, 1 get)
    # Spike to 10 requests per snapshot
    for _ in range(10):
        scaler.record_metrics(resource_id, usage_count=10, latency_ms=50)

    prediction = scaler.predict_scaling_needs(resource_id)
    print(f"Usage spike prediction: {prediction}")

    if prediction and "Spiking usage trend" in prediction["reason"]:
        print("\nSUCCESS: ResourceScaler correctly predicted scaling need due to usage spike.")
    else:
        print("\nWARNING: Usage spike prediction not triggered. Check thresholds.")


if __name__ == "__main__":
    asyncio.run(test_phase_117())
