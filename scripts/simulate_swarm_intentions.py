import asyncio

# Ensure project root is in PYTHONPATH
import sys
from datetime import datetime
from pathlib import Path

root_path = Path(__file__).parent.parent
if str(root_path) not in sys.path:
    sys.path.append(str(root_path))

from src.shared_state import get_shared_state_manager


async def simulate_intentions():
    print("--- Simulating Swarm Intentions (Redis Sync Test) ---")
    sm = get_shared_state_manager()

    # Reset intentions
    await sm.set("swarm.intentions", {}, agent_name="simulation_master")

    agents = [
        {"name": "LegalNavigatorAgent", "goal": "Audit contract compliance", "brief": "Analyzing Section 4.2"},
        {"name": "FinanceControllerAgent", "goal": "Budget forecast Q1", "brief": "Calculating burn rate"},
        {"name": "DevOpsEngineerAgent", "goal": "Deploy multi-swarm cluster", "brief": "Configuring K8s pods"},
        {"name": "GeneralistAgent", "goal": "Triage incoming requests", "brief": "Processing user query #102"},
    ]

    statuses = ["active", "thinking", "executing", "completed"]

    try:
        for i in range(10):
            intentions = {}
            for agent in agents:
                status = statuses[(i + agents.index(agent)) % len(statuses)]
                intentions[agent["name"]] = {
                    "status": status,
                    "goal": agent["goal"],
                    "brief": f"{agent['brief']} (Step {i+1}/10)",
                    "timestamp": datetime.now().isoformat(),
                }

            print(f"Updating intentions (Step {i+1}/10)...")
            await sm.set("swarm.intentions", intentions, agent_name="simulation_master")
            await asyncio.sleep(2)

        print("Simulation completed.")
    finally:
        await sm.close()


if __name__ == "__main__":
    asyncio.run(simulate_intentions())
