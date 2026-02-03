import asyncio

from src.logging_config import get_logger
from src.memory.compressor import get_memory_compressor
from src.memory.manager import get_memory_manager

logger = get_logger(__name__)


async def test_memory_compression():
    logger.info("Starting Phase 170: MemoryCompressor Test...")

    memory = get_memory_manager()
    compressor = get_memory_compressor()

    # 1. Add some redundant memories
    topic = "infra_setup"
    memory.add(
        "Agent A decided to use AWS for the infrastructure because of its scalability.",
        {"agent": "agent_a", "topic": topic},
    )
    memory.add(
        "Agent B confirmed that AWS is the best choice for our scaling needs.", {"agent": "agent_b", "topic": topic}
    )
    memory.add(
        "Agent C noted that AWS costs are within budget for the initial setup.", {"agent": "agent_c", "topic": topic}
    )
    memory.add(
        "Final decision: Proceed with AWS deployment on region us-east-1.", {"agent": "orchestrator", "topic": topic}
    )
    memory.add(
        "Note: us-east-1 is selected for maximum availability of services.",
        {"agent": "devops", "topic": topic},
    )

    logger.info("Added 5 redundant memory items.")

    # 2. Verify initial count
    initial_results = memory.search(topic, limit=10)
    assert len(initial_results) >= 5

    # 3. Run compression
    logger.info("Running memory compression...")
    await compressor.compress_memory(query=topic)

    # 4. Verify final state
    # Use a broad search to find the condensed item
    final_results = memory.search("*", limit=100)

    condensed_items = [m for m in final_results if m.metadata.get("type") == "condensed_memory"]

    if not condensed_items:
        # Try searching specifically for the topic if broad search fails
        final_results = memory.search(topic, limit=100)
        condensed_items = [m for m in final_results if m.metadata.get("type") == "condensed_memory"]

    assert len(condensed_items) >= 1
    logger.info(f"Condensed memory content: {condensed_items[0].content}")
    logger.info(f"Compression ratio: {condensed_items[0].metadata.get('compression_ratio')}")

    logger.info("PHASE 170: MemoryCompressor Test PASSED!")


if __name__ == "__main__":
    asyncio.run(test_memory_compression())
