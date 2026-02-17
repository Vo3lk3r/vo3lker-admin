from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from src.agents import market_equilibrium as me_mod
from src.agents.market_models import ResourceType


class _FakeMemory:
    def __init__(self, items, fail_add: bool = False):
        self._items = items
        self.fail_add = fail_add
        self.add_calls = 0

    def search(self, *_args, **_kwargs):
        return self._items

    def add(self, **_kwargs):
        self.add_calls += 1
        if self.fail_add:
            raise RuntimeError("add failed")


class _FakeState:
    def __init__(self, fail_set: bool = False):
        self.fail_set = fail_set
        self.calls = 0

    async def set(self, *_args, **_kwargs):
        self.calls += 1
        if self.fail_set:
            raise RuntimeError("set failed")


@pytest.mark.asyncio
async def test_run_analysis_handles_malformed_orders(monkeypatch: pytest.MonkeyPatch):
    items = [
        SimpleNamespace(
            metadata={
                "type": "market_order",
                "resource": "cpu",
                "order_type": "buy",
                "status": "open",
                "amount": "2",
                "price": "3.5",
            }
        ),
        SimpleNamespace(
            metadata={
                "type": "market_order",
                "resource": "cpu",
                "order_type": "sell",
                "status": "open",
                "amount": 1,
                "price": 2,
            }
        ),
        SimpleNamespace(
            metadata={
                "type": "market_order",
                "resource": "cpu",
                "order_type": "buy",
                "status": "open",
                "amount": "oops",
                "price": "x",
            }
        ),
        SimpleNamespace(metadata=["bad-shape"]),
    ]
    fake_memory = _FakeMemory(items)
    fake_state = _FakeState()
    fake_settings = SimpleNamespace(
        repo_root=Path("."),
    )

    me_mod.MarketEquilibriumEngine._instance = None
    monkeypatch.setattr(me_mod, "settings", fake_settings, raising=False)
    monkeypatch.setattr(me_mod, "get_memory_manager", lambda: fake_memory)
    monkeypatch.setattr(me_mod, "get_shared_state_manager", lambda: fake_state)

    engine = me_mod.MarketEquilibriumEngine()
    analysis = await engine.run_analysis()

    assert "resources" in analysis
    assert set(analysis["resources"].keys()) == {r.value for r in ResourceType}
    cpu = analysis["resources"]["cpu"]
    assert cpu["demand"] == 2.0
    assert cpu["supply"] == 1.0
    assert cpu["equilibrium_price"] == 2.75
    assert fake_state.calls == 1
    assert fake_memory.add_calls == 1


@pytest.mark.asyncio
async def test_run_analysis_tolerates_side_effect_failures(monkeypatch: pytest.MonkeyPatch):
    items = [
        SimpleNamespace(
            metadata={
                "type": "market_order",
                "resource": "tokens",
                "order_type": "sell",
                "status": "open",
                "amount": 2,
                "price": 1,
            }
        )
    ]
    fake_memory = _FakeMemory(items, fail_add=True)
    fake_state = _FakeState(fail_set=True)
    fake_settings = SimpleNamespace(repo_root=Path("."))

    me_mod.MarketEquilibriumEngine._instance = None
    monkeypatch.setattr(me_mod, "settings", fake_settings, raising=False)
    monkeypatch.setattr(me_mod, "get_memory_manager", lambda: fake_memory)
    monkeypatch.setattr(me_mod, "get_shared_state_manager", lambda: fake_state)

    engine = me_mod.MarketEquilibriumEngine()
    analysis = await engine.run_analysis()

    assert isinstance(analysis["global_index"], float)
    assert engine.get_suggested_price(ResourceType.CPU) == 1.0
