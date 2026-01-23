import uuid

import pytest

from src.memory.vector_store import VectorMemory


@pytest.fixture
def memory_store():
    """Create an ephemeral memory store for testing."""
    # use_ephemeral=True forces EphemeralClient, avoiding disk usage
    # Use unique collection name to ensure isolation between tests
    collection_name = f"test_collection_{uuid.uuid4()}"
    return VectorMemory(collection_name=collection_name, use_ephemeral=True)


def test_memory_initialization(memory_store):
    """Verify memory initializes with correct client type."""
    assert memory_store.collection_name.startswith("test_collection_")
    # Basic check to ensure client is active
    assert memory_store.client.heartbeat() is not None


def test_add_and_search_memory(memory_store):
    """Verify adding and searching for content."""
    # Add a memory
    doc_id = memory_store.add(
        content="The project code is stored in /src directory",
        metadata={"category": "documentation", "priority": "high"},
    )
    assert doc_id is not None
    assert isinstance(doc_id, str)

    # Search for it
    results = memory_store.search("where is the code?", limit=1)

    assert len(results) == 1
    assert "src directory" in results[0].content
    assert results[0].metadata["category"] == "documentation"


def test_search_no_results(memory_store):
    """Verify search handles empty or irrelevant queries gracefully."""
    results = memory_store.search("completely irrelevant query about dinosaurs", min_score=0.99)
    # Depending on embedding model, it might still return something with low score if we don't filter
    # But we set min_score=0.99, so it should be empty
    assert len(results) == 0


def test_clear_memory(memory_store):
    """Verify clearing memory removes all items."""
    memory_store.add("Item 1")
    memory_store.add("Item 2")

    assert memory_store.collection.count() == 2

    memory_store.clear()

    assert memory_store.collection.count() == 0
