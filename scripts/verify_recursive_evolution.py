import asyncio
import json
import logging
from pathlib import Path

from src.memory.manager import get_memory_manager
from src.optimization.recursive_evolution import RecursiveEvolutionEngine

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("VerifyRecursiveEvolution")


async def verify():
    # 1. Setup Mock Memory Data
    memory = get_memory_manager()
    agent_id = "test_agent_alpha"

    logger.info(f"Injecting mock failures for {agent_id}...")
    memory.add(
        content=f"ERROR: Agent [{agent_id}] failed to parse the JSON output correctly. The response was truncated.",
        metadata={"type": "training_result", "agent_id": agent_id, "status": "failure"},
    )
    memory.add(
        content=f"Feedback for [{agent_id}]: The tone was too informal and it missed the safety constraints.",
        metadata={"type": "training_result", "agent_id": agent_id, "status": "partial_success"},
    )

    # 2. Initialize Engine (using a mock or real LLM)
    # We'll use a real LLM if available, otherwise it might fail/fallback
    engine = RecursiveEvolutionEngine()

    # 3. Run Evolution Cycle for the specific agent (Cycle 1)
    logger.info("Running evolution cycle 1...")
    result1 = await engine.run_evolution_cycle(agent_ids=[agent_id])

    # 4. Verify results Cycle 1
    logger.info(f"Evolution Result 1: {json.dumps(result1, indent=2)}")

    if result1["status"] == "completed" and any(opt["agent_id"] == agent_id for opt in result1["optimized_agents"]):
        logger.info("✅ SUCCESS: Cycle 1 optimized the target agent.")
    else:
        logger.error("❌ FAILURE: Cycle 1 did not optimize the target agent.")

    # 5. Run Evolution Cycle again (Cycle 2)
    logger.info("Injecting more mock failures for cycle 2...")
    memory.add(
        content=f"ERROR: Agent [{agent_id}] still has issues with output length.",
        metadata={"type": "training_result", "agent_id": agent_id, "status": "failure"},
    )

    logger.info("Running evolution cycle 2...")
    result2 = await engine.run_evolution_cycle(agent_ids=[agent_id])
    logger.info(f"Evolution Result 2: {json.dumps(result2, indent=2)}")

    # 6. Check prompts.json for versioning
    from src.prompts import _get_prompts_file

    prompts_file = _get_prompts_file()
    prompts_data = json.loads(prompts_file.read_text(encoding="utf-8"))
    agent_prompt = next(p for p in prompts_data["prompts"] if p["id"] == agent_id)
    version = agent_prompt.get("metadata", {}).get("version", "1.0")
    history = agent_prompt.get("metadata", {}).get("history", [])

    logger.info(f"Final version: {version}")
    logger.info(f"History length: {len(history)}")

    if version >= "1.2" and len(history) >= 2:
        logger.info("✅ SUCCESS: Versioning and history correctly updated over multiple cycles.")
    else:
        logger.error(f"❌ FAILURE: Versioning or history mismatch. Version: {version}, History: {len(history)}")

    # 7. Check evolution history file
    history_file = Path("promptops/evolution_history.json")
    if history_file.exists():
        history = json.loads(history_file.read_text())
        logger.info(f"History entry count: {len(history['evolution_cycles'])}")
        if len(history["evolution_cycles"]) > 0:
            logger.info("✅ SUCCESS: Evolution history recorded.")
    else:
        logger.error("❌ FAILURE: Evolution history file missing.")


if __name__ == "__main__":
    asyncio.run(verify())
