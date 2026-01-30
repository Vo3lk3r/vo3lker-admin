"""
PHASE 135: Autonomous Recovery Engine Entry Point.
This module provides a unified interface to trigger the recovery workflow.
"""

import argparse
import asyncio
import os
import sys

import structlog

from src.logging_config import configure_logging
from src.orchestration.recovery_workflow import get_recovery_workflow
from src.run_context import run_context


def parse_args():
    parser = argparse.ArgumentParser(description="VO3LK3R Autonomous Recovery Engine (Phase 135)")
    parser.add_argument("--run-id", help="Run ID to associate with this recovery")
    parser.add_argument(
        "--env", choices=["dev", "prod"], default=os.environ.get("VO3LK3R_ENV", "dev"), help="Environment"
    )
    parser.add_argument("--reason", default="unknown", help="Reason for recovery trigger")
    parser.add_argument("--max-attempts", type=int, default=3, help="Maximum recovery attempts")
    return parser.parse_args()


async def main():
    args = parse_args()

    # Set environment for this run
    os.environ["VO3LK3R_ENV"] = args.env

    # Configure logging
    configure_logging()
    logger = structlog.get_logger("recovery_engine")

    run_id = args.run_id or os.environ.get("VO3LKR_RUN_ID")

    with run_context(run_id=run_id) as active_run_id:
        logger.info(
            "Starting Autonomous Recovery Engine", phase="135", run_id=active_run_id, env=args.env, reason=args.reason
        )

        # Real orchestrator would be imported here in a full system
        # For now, we use a more robust mock that can be passed to the workflow
        from src.orchestrator import AgentOrchestrator

        orchestrator = AgentOrchestrator()

        workflow = get_recovery_workflow(orchestrator)

        attempts = 0
        success = False

        while attempts < args.max_attempts and not success:
            attempts += 1
            logger.info("Recovery attempt starting", attempt=attempts, max_attempts=args.max_attempts)
            success = await workflow.execute_recovery_sequence()

            if success:
                logger.info("Recovery successful", attempt=attempts)
            else:
                logger.warning("Recovery attempt failed", attempt=attempts)
                if attempts < args.max_attempts:
                    await asyncio.sleep(2**attempts)  # Exponential backoff

        if success:
            logger.info("System is back in RUNNING state")
            sys.exit(0)
        else:
            logger.error("Recovery failed after maximum attempts. Manual intervention required.")
            sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
