from __future__ import annotations

import pytest

from src.hotfix_engine import HotFixEngine, HotFixError


class _Txn:
    def __init__(self, state):
        self.state = state

    async def __aenter__(self):
        return self.state

    async def __aexit__(self, exc_type, exc, tb):
        return False


class _StateManager:
    def __init__(self):
        self.store = {}

    def transaction(self):
        return _Txn(self.store)


def _engine() -> HotFixEngine:
    e = object.__new__(HotFixEngine)
    e.state_manager = _StateManager()
    return e


@pytest.mark.asyncio
async def test_apply_fix_rejects_invalid_payload_and_missing_action():
    e = _engine()
    assert (await e.apply_fix("bad"))["status"] == "failed"  # type: ignore[arg-type]
    assert (await e.apply_fix({"self_healing_possible": True}))["status"] == "failed"
    assert (await e.apply_fix({"self_healing_possible": False, "action": "config:x=1"}))["status"] == "skipped"


@pytest.mark.asyncio
async def test_apply_config_fix_parses_bool_int_float_and_json():
    e = _engine()
    await e._apply_config_fix("a=true")
    await e._apply_config_fix("b=-2")
    await e._apply_config_fix("c=3.5")
    await e._apply_config_fix('d={"x":1}')
    assert e.state_manager.store["a"] is True
    assert e.state_manager.store["b"] == -2
    assert e.state_manager.store["c"] == 3.5
    assert e.state_manager.store["d"] == {"x": 1}


@pytest.mark.asyncio
async def test_apply_config_fix_rejects_empty_key():
    e = _engine()
    with pytest.raises(HotFixError):
        await e._apply_config_fix(" =1")
