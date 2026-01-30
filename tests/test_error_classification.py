import asyncio
import logging
import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent.parent))

from src.agents.base import Agent, AgentConfig
from src.errors import LLMLogicError, LLMTransientError

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("TestErrorClassification")


class MockErrorAgent(Agent):
    def __init__(self, config: AgentConfig, error_type: str):
        super().__init__(config)
        self.error_type = error_type
        self.attempts = 0

    async def _execute(self, input_data: dict):
        self.attempts += 1
        logger.info(f"Execution attempt {self.attempts} for error type: {self.error_type}")

        if self.attempts == 1:
            if self.error_type == "transient":
                logger.info("Simulating Transient Error (e.g. Rate Limit)")
                raise LLMTransientError("Simulated 429 Rate Limit")
            else:
                logger.info("Simulating Logic Error (e.g. Validation Failure)")
                raise LLMLogicError("Simulated Logic/Validation Failure")

        return {"status": "success", "attempts": self.attempts, "error_resolved": self.error_type}


async def main():
    print("\n=== STARTING ERROR CLASSIFICATION TEST ===\n")

    # 1. Test Transient Error (Should wait and retry)
    config_transient = AgentConfig(name="TransientTestAgent", agent_type="mock", retries=1, retry_delay=1.0)
    agent_transient = MockErrorAgent(config_transient, "transient")

    print("--- Running Transient Error Test (Expected: Delay 1.0s) ---")
    result_t = await agent_transient.run({"test": "transient"})
    print(f"Result: {result_t.status}, Retries used: {result_t.retries_used}")

    # 2. Test Logic Error (Should trigger immediate refactor/retry)
    config_logic = AgentConfig(
        name="LogicTestAgent", agent_type="mock", retries=1, retry_delay=5.0
    )  # High delay to prove it's bypassed
    agent_logic = MockErrorAgent(config_logic, "logic")

    print("\n--- Running Logic Error Test (Expected: Bypassed Delay 0.5s) ---")
    result_l = await agent_logic.run({"test": "logic"})
    print(f"Result: {result_l.status}, Retries used: {result_l.retries_used}")

    print("\n=== TEST COMPLETED. CHECK output/traces/ FOR DETAILS ===\n")


if __name__ == "__main__":
    asyncio.run(main())
