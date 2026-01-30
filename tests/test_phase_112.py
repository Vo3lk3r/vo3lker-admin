import pytest

from src.memory.holographic_index import HolographicMemoryManager
from src.memory.manager import MemoryManager


@pytest.mark.asyncio
async def test_phase_112_holographic_synthesis():
    # Use a real MemoryManager with dummy embeddings
    base_memory = MemoryManager()
    base_memory.clear()
    holographic = HolographicMemoryManager(base_memory=base_memory)

    # 1. Add some related memories
    topic = "Quantum Alignment"
    holographic.add(f"Memory 1 about {topic}: Stability is key.")
    holographic.add(f"Memory 2 about {topic}: Coherence matters.")
    holographic.add(f"Memory 3 about {topic}: Entropy must be low.")

    # 2. Trigger synthesis
    await holographic.synthesize_holographic_nodes(topic)

    # 3. Verify holographic node exists
    results = holographic.search(topic, limit=5)

    hologram_found = any("HOLOGRAPHIC NODE" in item.content for item in results)
    assert hologram_found, "Holographic node should be synthesized and searchable"

    # 4. Verify hierarchical search
    # The holographic node should be at the top or at least present
    assert "HOLOGRAPHIC NODE" in results[0].content or "HOLOGRAPHIC NODE" in results[1].content


@pytest.mark.asyncio
async def test_phase_112_hierarchical_retrieval():
    base_memory = MemoryManager()
    base_memory.clear()
    holographic = HolographicMemoryManager(base_memory=base_memory)

    topic = "Ethics Protocol"
    holographic.add("Ethics rule 1: Do no harm.")

    # Manually add a holographic node
    holographic.add(
        content=f"HOLOGRAPHIC NODE (Topic: {topic}): Summary of ethics.",
        metadata={"type": "holographic_node", "topic": topic},
    )

    context = holographic.retrieve_context(topic)
    assert "HOLOGRAPHIC NODE" in context
    assert "Do no harm" in context
