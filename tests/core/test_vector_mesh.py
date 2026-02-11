from __future__ import annotations

import pytest

from src.memory.vector_mesh import HybridVectorManager


class _FakeProvider:
    def __init__(self, *, add_raises: bool = False, query_raises: bool = False, query_result=None):
        self.add_raises = add_raises
        self.query_raises = query_raises
        self.query_result = query_result
        self.add_calls = []
        self.query_calls = []

    async def add_documents(self, documents, metadatas, ids):
        self.add_calls.append((documents, metadatas, ids))
        if self.add_raises:
            raise RuntimeError("add failed")

    async def query(self, query_text, n_results=5):
        self.query_calls.append((query_text, n_results))
        if self.query_raises:
            raise RuntimeError("query failed")
        return self.query_result


@pytest.mark.asyncio
async def test_add_to_all_ignores_mismatched_lengths(monkeypatch):
    monkeypatch.setattr(HybridVectorManager, "_init_providers", lambda self: None)
    manager = HybridVectorManager()
    p = _FakeProvider()
    manager.providers = [p]

    await manager.add_to_all(documents=["a"], metadatas=[{"k": 1}, {"k": 2}], ids=["id1"])
    assert p.add_calls == []


@pytest.mark.asyncio
async def test_add_to_all_continues_on_provider_error(monkeypatch):
    monkeypatch.setattr(HybridVectorManager, "_init_providers", lambda self: None)
    manager = HybridVectorManager()
    bad = _FakeProvider(add_raises=True)
    good = _FakeProvider()
    manager.providers = [bad, good]

    await manager.add_to_all(documents=["a"], metadatas=[{"k": 1}], ids=["id1"])
    assert len(bad.add_calls) == 1
    assert len(good.add_calls) == 1


@pytest.mark.asyncio
async def test_smart_query_rejects_empty_query(monkeypatch):
    monkeypatch.setattr(HybridVectorManager, "_init_providers", lambda self: None)
    manager = HybridVectorManager()
    manager.providers = [_FakeProvider(query_result={"ok": True})]

    out = await manager.smart_query("   ")
    assert out == {"error": "Empty query text"}


@pytest.mark.asyncio
async def test_smart_query_fallbacks_and_wraps_non_dict_result(monkeypatch):
    monkeypatch.setattr(HybridVectorManager, "_init_providers", lambda self: None)
    manager = HybridVectorManager()
    p1 = _FakeProvider(query_raises=True)
    p2 = _FakeProvider(query_result=["x", "y"])
    manager.providers = [p1, p2]

    out = await manager.smart_query("hello", n_results=3)
    assert out == {"result": ["x", "y"]}
    assert p1.query_calls == [("hello", 3)]
    assert p2.query_calls == [("hello", 3)]


@pytest.mark.asyncio
async def test_smart_query_returns_error_when_all_providers_fail(monkeypatch):
    monkeypatch.setattr(HybridVectorManager, "_init_providers", lambda self: None)
    manager = HybridVectorManager()
    manager.providers = [_FakeProvider(query_raises=True), _FakeProvider(query_result=None)]

    out = await manager.smart_query("hello")
    assert out == {"error": "No vector providers available"}
