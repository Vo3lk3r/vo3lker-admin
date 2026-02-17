import asyncio
import json
import logging
from pathlib import Path

from src.agents.neural_synthesis import get_multi_swarm_orchestrator
from src.logging_config import configure_logging


def _to_jsonable(value):
    if isinstance(value, str | int | float | bool) or value is None:
        return value
    if isinstance(value, dict):
        return {str(k): _to_jsonable(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_to_jsonable(v) for v in value]
    if hasattr(value, "__dict__"):
        return _to_jsonable(vars(value))
    return str(value)


async def run_deep_scan():
    configure_logging()
    logger = logging.getLogger("deep_scan")

    logger.info("Starting VO3LK3R Deep Scan & Blindspot Analysis...")

    orchestrator = get_multi_swarm_orchestrator()

    # Goal: Use the new knowledge (Legal Cases) to perform a comprehensive compliance audit
    # and identify any structural blindspots in the current repository.
    goal = """
    Perform a comprehensive system audit using the new knowledge from legal_cases.csv and CASE-001.
    Identify any structural blindspots, orphaned files, or configuration inconsistencies.
    Validate if the current Multi-Swarm architecture can handle complex cross-domain reasoning
    between Legal, Finance, and DevOps.
    """

    logger.info(f"Executing Multi-Swarm Workflow with goal: {goal}")

    try:
        result_raw = await orchestrator.run_workflow(
            {
                "goal": goal,
                "available_agents": ["LegalNavigatorAgent", "FinanceControllerAgent", "DevOpsEngineerAgent"],
                "federated_learning_enabled": True,
                "optimization_enabled": True,
            }
        )
        result = _to_jsonable(result_raw)
        if not isinstance(result, dict):
            result = {"status": "unknown", "result": result}

        output_path = Path("output/deep_scan_result.json")
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)

        logger.info(f"Deep scan completed successfully. Result saved to {output_path}")

        if result.get("status") == "success":
            logger.info("SYSTEM INTEGRITY: HIGH")
        else:
            logger.warning(f"SYSTEM INTEGRITY: WARN (Status: {result.get('status')})")

    except Exception as e:
        logger.error(f"Deep scan failed: {e}", exc_info=True)


if __name__ == "__main__":
    asyncio.run(run_deep_scan())
