import argparse
import asyncio
import logging
import os
import sys

# Add root directory to path to ensure imports work
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.logging_config import configure_logging
from training_room.manager import TrainingManager


async def run():
    parser = argparse.ArgumentParser(description="Vo3lk3r Training Room Runner")
    parser.add_argument("scenario", nargs="?", help="Name of the scenario to run")
    parser.add_argument("--list", action="store_true", help="List available scenarios")

    args = parser.parse_args()

    # Configure logging
    configure_logging()
    logging.getLogger("TrainingRoomRunner")

    manager = TrainingManager()

    if args.list:
        scenarios = manager.list_scenarios()
        print("\nAvailable Training Scenarios:")
        for s in scenarios:
            print(f" - {s}")
        return

    if not args.scenario:
        parser.print_help()
        return

    try:
        print(f"\n🚀 Running training scenario: {args.scenario}...")
        report = await manager.run_scenario(args.scenario)

        print("\n--- Training Results ---")
        print(f"Status: {report['status']}")
        print(f"Session ID: {report['session_id']}")
        print(f"Duration: {report['duration']:.2f}s")

        if report["status"] == "success":
            print("\n✅ Training successfully completed.")
        else:
            print(f"\n❌ Training failed: {report.get('error')}")

    except Exception as e:
        print(f"\n❌ Error: {str(e)}")


if __name__ == "__main__":
    asyncio.run(run())
