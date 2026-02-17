from __future__ import annotations

import pytest

from src.memory.prefetcher import ContextPrefetcher


class _FakeSpec:
    def __init__(self, next_agents):
        self.next_agents = next_agents

    def predict_next_agents(self, *_args, **_kwargs):
        return self.next_agents


class _FakeMemory:
    def __init__(self, results):
        self.results = results

    def search(self, **_kwargs):
        return self.results


def _prefetcher(next_agents, results):
    p = object.__new__(ContextPrefetcher)
    p.memory = _FakeMemory(results)
    p.forecaster = None
    p.spec_engine = _FakeSpec(next_agents)
    p._prefetch_cache = {}
    import asyncio

    p._lock = asyncio.Lock()
    return p


@pytest.mark.asyncio
async def test_prefetch_for_workflow_handles_invalid_shapes():
    p = _prefetcher(next_agents="bad", results=[type("R", (), {"content": "x"})()])
    await p.prefetch_for_workflow(workflow="bad", completed_agents=None)  # type: ignore[arg-type]
    assert p._prefetch_cache == {}


@pytest.mark.asyncio
async def test_prefetch_for_workflow_filters_empty_agent_names():
    result_obj = type("R", (), {"content": "ctx"})()
    p = _prefetcher(next_agents=["A1", "", None], results=[result_obj, type("R2", (), {"content": None})()])
    await p.prefetch_for_workflow(workflow=["A1"], completed_agents=[])
    assert "A1" in p._prefetch_cache
    assert p._prefetch_cache["A1"]["results"] == ["ctx"]


def test_get_prefetched_context_returns_none_for_bad_cache_entry():
    p = _prefetcher(next_agents=[], results=[])
    p._prefetch_cache["x"] = "bad"
    assert p.get_prefetched_context("x") is None
