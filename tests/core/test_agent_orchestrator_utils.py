from __future__ import annotations

import sys
from types import ModuleType

from src.agent_orchestrator_utils import NullEngine, safe_import


def test_safe_import_returns_real_callable():
    fn = safe_import("math", "sqrt")
    assert callable(fn)
    assert fn(9) == 3.0


def test_safe_import_falls_back_for_missing_module():
    getter = safe_import("module_that_does_not_exist_xyz", "get_engine")
    engine = getter()
    assert isinstance(engine, NullEngine)


def test_safe_import_falls_back_for_missing_attribute():
    getter = safe_import("math", "not_here")
    engine = getter()
    assert isinstance(engine, NullEngine)


def test_safe_import_falls_back_for_non_callable(monkeypatch):
    module_name = "tmp_non_callable_module"
    mod = ModuleType(module_name)
    mod.engine = 123
    monkeypatch.setitem(sys.modules, module_name, mod)

    getter = safe_import(module_name, "engine")
    engine = getter()
    assert isinstance(engine, NullEngine)


def test_null_engine_basics():
    engine = NullEngine()
    assert engine.is_action_allowed(action="x") is True
    assert engine.get_budget_usage() == 0.0
    assert engine.get_latest_threat_level() == 0.0
    assert engine.get_drift_metrics()["status"] == "stable"
