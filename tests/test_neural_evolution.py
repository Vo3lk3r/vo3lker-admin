import asyncio
import json
import logging
import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path.cwd()))

from src.agents.neural_synthesis import AutonomousNeuralEvolutionEngine
from src.llm_client import LLMClient


async def test_neural_evolution():
    logging.basicConfig(level=logging.INFO)
    print("Testing AutonomousNeuralEvolutionEngine.evolve_neural_dna...")

    llm = LLMClient()
    engine = AutonomousNeuralEvolutionEngine(llm)

    historical_performance = [
        {"iteration": 3100, "success": True, "score": 0.9},
        {"iteration": 3101, "success": False, "error": "test error"},
    ]

    try:
        result = await engine.evolve_neural_dna("test_session_123", historical_performance)
        print("SUCCESS: Evolution proposal generated.")
        print(json.dumps(result, indent=2))
    except Exception as e:
        print(f"FAILURE: {e}")


if __name__ == "__main__":
    asyncio.run(test_neural_evolution())
