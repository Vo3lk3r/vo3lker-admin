import pytest

from src.memory.vector_store import DummyEF, VectorStore


@pytest.fixture
def temp_vector_store(tmp_path):
    test_dir = str(tmp_path / "chroma_db")
    store = VectorStore(collection_name="test_collection", persist_dir=test_dir)
    return store


def test_dummy_ef():
    ef = DummyEF()
    embeddings = ef(["test document", "another one"])
    assert len(embeddings) == 2
    assert len(embeddings[0]) == 128
    assert all(v == 0.0 for v in embeddings[0])


def test_vector_store_add_and_query(temp_vector_store):
    docs = ["Hello world", "Agent system analysis", "Quantum computing"]
    metadatas = [{"source": "test1"}, {"source": "test2"}, {"source": "test3"}]

    ids = temp_vector_store.add_documents(docs, metadatas)
    assert len(ids) == 3

    # Test empty query (latest docs)
    results = temp_vector_store.query("", n_results=2)
    assert len(results) == 2
    # Newest first
    assert results[0].document == "Quantum computing"
    assert results[1].document == "Agent system analysis"


def test_vector_store_keyword_fallback(temp_vector_store):
    docs = ["The quick brown fox", "Jumped over the lazy dog", "System interlock active"]
    temp_vector_store.add_documents(docs)

    # Test keyword matching (DummyEF means it fallbacks to keyword search)
    results = temp_vector_store.query("fox", n_results=1)
    assert len(results) == 1
    assert "fox" in results[0].document.lower()

    results = temp_vector_store.query("interlock", n_results=1)
    assert len(results) == 1
    assert "interlock" in results[0].document.lower()


def test_vector_store_no_results(temp_vector_store):
    temp_vector_store.add_documents(["Some data"])
    results = temp_vector_store.query("nonexistentword", n_results=5)
    # With DummyEF and current implementation, it might return empty or everything if not filtered
    # Let's check current behavior and then refine it.
    pass
