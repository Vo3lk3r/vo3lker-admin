import pytest
import asyncio
from unittest.mock import AsyncMock, patch
from src.memory.compressor import get_memory_compressor
from src.memory.manager import get_memory_manager

@pytest.mark.asyncio
async def test_phase_170_memory_compression():
    """
    Test Phase 170: Memory Compression.
    Verifies that multiple similar memories are summarized into one.
    """
    # Use get_memory_manager() to ensure singleton instance is used
    memory = get_memory_manager()
    memory.clear()

    # 1. Add some related memories (at least 5 required by logic)
    agent_tag = "research_bot"
    memories = [
        "The project Vo3lk3r was started in January 2026.",
        "Vo3lk3r is a multi-agent framework for automation.",
        "The core focus of Vo3lk3r is parallel execution and safety.",
        "Vo3lk3r uses Docker and Kubernetes for containerization.",
        "The framework supports real-time monitoring via Prometheus."
    ]

    for content in memories:
        memory.add(content, {"agent": agent_tag, "topic": "vo3lkr_intro"})

    # Check count via the public interface if possible, or directly from store if needed
    # MemoryManager doesn't have count(), but it has vector_store.count()
    from src.memory.manager import MemoryManager
    if isinstance(memory, MemoryManager):
        assert memory.vector_store.count() == 5

    # 2. Setup Compressor
    # Mock LLM to avoid real calls
    mock_llm = AsyncMock()
    mock_llm.generate_async.return_value = {
        "content": "Vo3lk3r is a multi-agent automation framework focusing on safety, containerization, and monitoring."
    }

    compressor = get_memory_compressor(llm=mock_llm)

    # 3. Trigger Compression
    await compressor.compress_memory(threshold=0.0)

    # 4. Verify Outcomes
    # The original 5 should be deleted, and 1 new summary added
    if isinstance(memory, MemoryManager):
        count = memory.vector_store.count()
        assert count == 1

    results = memory.search("Vo3lk3r")
    assert "automation framework" in results[0].content
    assert results[0].metadata["type"] == "condensed_memory"
    assert results[0].metadata["agent"] == agent_tag

    print("\nPHASE 170 Verified: Memory successfully compressed.")
