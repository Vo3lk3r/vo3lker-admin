from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.memory.distiller import MemoryDistiller


class _MemoryStub:
    def __init__(self, results):
        self.results = results
        self.added = []

    def search(self, topic, limit=20):
        return self.results

    async def add(self, content, metadata):
        self.added.append((content, metadata))


class _LLMStub:
    def __init__(self, response):
        self.response = response

    async def generate_async(self, **kwargs):
        return self.response


@pytest.mark.asyncio
async def test_distiller_returns_empty_for_invalid_topic(monkeypatch):
    memory = _MemoryStub([SimpleNamespace(content="x")])
    monkeypatch.setattr("src.memory.distiller.get_memory_manager", lambda: memory)
    monkeypatch.setattr("src.memory.distiller.render", lambda *_a, **_k: "prompt")
    distiller = MemoryDistiller(llm=_LLMStub({"content": "insight"}))
    assert await distiller.distill_recent_memories("", limit=5) == ""


@pytest.mark.asyncio
async def test_distiller_skips_empty_contents(monkeypatch):
    memory = _MemoryStub([SimpleNamespace(content=""), SimpleNamespace(content=None)])
    monkeypatch.setattr("src.memory.distiller.get_memory_manager", lambda: memory)
    monkeypatch.setattr("src.memory.distiller.render", lambda *_a, **_k: "prompt")
    distiller = MemoryDistiller(llm=_LLMStub({"content": "insight"}))
    assert await distiller.distill_recent_memories("topic", limit=5) == ""


@pytest.mark.asyncio
async def test_distiller_accepts_non_dict_llm_response(monkeypatch):
    memory = _MemoryStub([SimpleNamespace(content="m1"), SimpleNamespace(content="m2")])
    monkeypatch.setattr("src.memory.distiller.get_memory_manager", lambda: memory)
    monkeypatch.setattr("src.memory.distiller.render", lambda *_a, **_k: "prompt")
    distiller = MemoryDistiller(llm=_LLMStub(" distilled "))
    out = await distiller.distill_recent_memories("topic", limit="bad")
    assert out == "distilled"
    assert len(memory.added) == 1
    assert memory.added[0][1]["topic"] == "topic"
