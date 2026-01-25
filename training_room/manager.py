import asyncio
import json
import logging
import os
from datetime import datetime
from typing import Any

from src.agents.base import AgentResult
from src.agents.neural_synthesis import get_multi_swarm_orchestrator

logger = logging.getLogger("TrainingRoom")


class TrainingManager:
    """
    Manages training sessions and simulations within the Vo3lk3r Training Room.
    Leverages Sandbox Prime and Mainnet Simulation engines for realistic testing.
    """

    def __init__(self, scenarios_dir: str = "training_room/scenarios", reports_dir: str = "training_room/reports"):
        self.scenarios_dir = scenarios_dir
        self.reports_dir = reports_dir
        self.orchestrator = get_multi_swarm_orchestrator()

        # Ensure directories exist
        os.makedirs(self.scenarios_dir, exist_ok=True)
        os.makedirs(self.reports_dir, exist_ok=True)

    async def run_scenario(self, scenario_name: str) -> dict[str, Any]:
        """Runs a specific training scenario by name."""
        scenario_path = os.path.join(self.scenarios_dir, f"{scenario_name}.json")
        if not os.path.exists(scenario_path):
            raise FileNotFoundError(f"Scenario '{scenario_name}' not found at {scenario_path}")

        with open(scenario_path) as f:
            scenario_data = json.load(f)

        logger.info(f"🚀 Starting training scenario: {scenario_name}")

        session_id = f"train_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{scenario_name}"

        # Prepare input for the orchestrator
        input_data = {
            "goal": scenario_data.get("goal", "Execute training simulation."),
            "session_id": session_id,
            "training_mode": True,
            "config": scenario_data.get("config", {}),
            "available_agents": scenario_data.get("agents", ["GeneralistAgent"]),
        }

        try:
            # Run the orchestration (this will trigger sandbox/evolution/etc based on goal)
            result: AgentResult = await self.orchestrator.run(input_data)

            report = {
                "scenario": scenario_name,
                "session_id": session_id,
                "timestamp": datetime.now().isoformat(),
                "status": result.status,
                "output": result.output,
                "token_usage": result.token_usage,
                "duration": result.duration_seconds,
                "error": result.error,
            }

            self._save_report(session_id, report)
            return report

        except Exception as e:
            logger.error(f"Error during training scenario {scenario_name}: {str(e)}")
            raise

    def _save_report(self, session_id: str, report: dict[str, Any]):
        report_path = os.path.join(self.reports_dir, f"{session_id}_report.json")
        with open(report_path, "w") as f:
            json.dump(report, f, indent=2)
        logger.info(f"✅ Training report saved to {report_path}")

    def list_scenarios(self) -> list[str]:
        """Lists available training scenarios."""
        return [f.replace(".json", "") for f in os.listdir(self.scenarios_dir) if f.endswith(".json")]


async def main():
    # Simple test run if called directly
    manager = TrainingManager()
    scenarios = manager.list_scenarios()
    if not scenarios:
        print("No scenarios found. Create a JSON file in training_room/scenarios/ first.")
    else:
        print(f"Available scenarios: {scenarios}")


if __name__ == "__main__":
    asyncio.run(main())
