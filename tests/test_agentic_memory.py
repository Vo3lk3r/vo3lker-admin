from src.memory.manager import get_memory_manager


def test_memory_persistence_and_recall():
    memory = get_memory_manager()
    memory.clear()

    # 1. Add memories
    memories = [
        ("The project uses Phase 13 for predictive analytics.", {"agent": "analyst", "topic": "analytics"}),
        ("Governance triggers use a Z-Score threshold of 2.0.", {"agent": "governor", "topic": "governance"}),
        ("The dashboard is built with Plotly and Flask.", {"agent": "developer", "topic": "ui"}),
    ]

    for content, metadata in memories:
        memory.add(content, metadata)

    # 2. Verify count
    assert memory.vector_store.count() == 3

    # 3. Test semantic search (Recall)
    # Search for predictive analytics
    results = memory.search("How does the project handle predictive analytics?")
    assert len(results) > 0
    assert "Phase 13" in results[0].content
    assert results[0].metadata["topic"] == "analytics"

    # Search for governance
    results = memory.search("What is the Z-Score threshold for governance?")
    assert len(results) > 0
    assert "2.0" in results[0].content
    assert results[0].metadata["agent"] == "governor"


def test_context_retrieval():
    memory = get_memory_manager()
    memory.clear()

    memory.add("The user preferred German for communication.", {"agent": "interactor"})
    memory.add("The system is running on Windows.", {"agent": "system"})

    context = memory.retrieve_context("What is the preferred language?")
    assert "German" in context
    assert "interactor" in context


if __name__ == "__main__":
    # Manual run
    test_memory_persistence_and_recall()
    test_context_retrieval()
    print("All memory tests passed!")
