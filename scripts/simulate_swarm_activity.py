import asyncio
import os
import sys
from datetime import datetime
from pathlib import Path

# Ensure project root is in PYTHONPATH
root_path = Path(__file__).parent.parent
if str(root_path) not in sys.path:
    sys.path.append(str(root_path))

from src.shared_state import get_shared_state_manager


async def simulate_intentions():
    print("--- Swarm Intention Simulation ---")
    os.environ["USE_REDIS"] = "true"
    manager = get_shared_state_manager()

    # Verify backend
    print(f"Active Backend: {manager.backend.__class__.__name__}")

    # Test Data
    intentions = {
        "DevOpsEngineerAgent": {
            "status": "starting",
            "goal": "Optimize container orchestration",
            "brief": "Analyzing docker-compose.yml for potential improvements.",
            "timestamp": datetime.now().isoformat(),
        },
        "FinanceControllerAgent": {
            "status": "completed",
            "goal": "Audit Q1 expenses",
            "brief": "Audit complete. No anomalies found.",
            "timestamp": datetime.now().isoformat(),
        },
        "GeneralistAgent": {
            "status": "failed",
            "goal": "Categorize user input",
            "brief": "Input too ambiguous for confident classification.",
            "timestamp": datetime.now().isoformat(),
        },
    }

    print("Writing intentions to 'swarm.intentions'...")
    await manager.set("swarm.intentions", intentions)

    # Verify write
    retrieved = manager.get("swarm.intentions")
    if retrieved == intentions:
        print("✅ SUCCESS: Intentions written and verified in SharedState.")
    else:
        print("❌ FAILURE: Data mismatch in SharedState.")

    await manager.close()


if __name__ == "__main__":
    asyncio.run(simulate_intentions())
