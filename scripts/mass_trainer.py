import asyncio
import logging
import sys
import time
from datetime import datetime

# Path Setup
sys.path.append(".")

from src.llm_client import LLMClient
from src.memory.manager import get_memory_manager
from src.optimization.adaptive_curriculum import AdaptiveCurriculumEngine
from src.optimization.scenario_generator import MassiveScenarioGenerator
from src.optimization.virtual_space import VirtualSpace

# Logging Setup
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)-8s] %(name)s - %(message)s",
    handlers=[logging.FileHandler("logs/mass_training.log"), logging.StreamHandler()],
)
logger = logging.getLogger("MassTrainer")


async def run_massive_training(total_scenarios: int = 100000, batch_size: int = 10000):
    """
    Executes a massive parallel training session in the Virtual Space.
    """
    logger.info(f"Initializing Scaled Mass Trainer for {total_scenarios} scenarios...")

    llm = LLMClient(ollama_model="llama3.1:8b")
    curriculum = AdaptiveCurriculumEngine(llm=llm)
    generator = MassiveScenarioGenerator(curriculum=curriculum)

    # Skaliert auf 2000 Worker für parallele Simulationen
    space = VirtualSpace(worker_count=2000)

    start_time = time.time()

    # 1. Generate Scenarios
    logger.info("Generating scenarios...")
    scenarios = generator.generate_bulk(total_scenarios)

    # 2. Run Simulation
    logger.info(f"Running simulation in Virtual Space (Batch Size: {batch_size})...")
    results = await space.start_massive_simulation(total_scenarios, batch_size=batch_size)

    # 3. Analyze & Aggregate Results
    success_count = sum(1 for r in results if r.success)
    avg_duration = sum(r.duration_ms for r in results) / len(results) if results else 0
    failures = {}
    for r in results:
        if not r.success:
            failures[r.failure_reason] = failures.get(r.failure_reason, 0) + 1

    # 4. Store Insights in Memory
    memory = get_memory_manager()
    summary = (
        f"MASS TRAINING SESSION ({datetime.now().isoformat()}):\n"
        f"Total Scenarios: {total_scenarios}\n"
        f"Success Rate: {success_count / total_scenarios * 100:.2f}%\n"
        f"Avg Simulation Time: {avg_duration:.4f}ms\n"
        f"Top Failures: {dict(sorted(failures.items(), key=lambda x: x[1], reverse=True)[:5])}"
    )

    memory.add(
        content=summary,
        metadata={
            "type": "mass_training_summary",
            "total_scenarios": total_scenarios,
            "success_rate": success_count / total_scenarios,
            "timestamp": datetime.now().isoformat(),
        },
    )

    duration = time.time() - start_time
    logger.info(f"Mass training completed in {duration:.2f}s. Summary stored in memory.")
    logger.info(f"Final Success Rate: {success_count / total_scenarios * 100:.2f}%")


async def main():
    # To reach 1,000,000 we might want to run this in a loop or increase the number
    # For now, let's start with 100,000 as a proof of concept to avoid resource exhaustion
    target = 100000
    if len(sys.argv) > 1:
        target = int(sys.argv[1])

    await run_massive_training(total_scenarios=target)


if __name__ == "__main__":
    asyncio.run(main())
