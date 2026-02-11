from __future__ import annotations

import types

from src import container as container_mod


class _ContainerStub:
    def __init__(self):
        self.wired_modules = None

    def wire(self, modules=None):
        self.wired_modules = list(modules or [])


def test_initialize_vo3lkr_wires_expected_modules(monkeypatch):
    c = _ContainerStub()
    monkeypatch.setattr(container_mod, "AppContainer", lambda: c)
    monkeypatch.setattr(
        container_mod.importlib,
        "import_module",
        lambda name: types.SimpleNamespace(__name__=name),
    )

    out = container_mod.initialize_vo3lkr()
    assert out is c
    assert [m.__name__ for m in c.wired_modules] == ["src.agent_orchestrator", "src.shared_state"]


def test_initialize_vo3lkr_skips_failed_module_import(monkeypatch):
    c = _ContainerStub()
    monkeypatch.setattr(container_mod, "AppContainer", lambda: c)

    def _import(name):
        if name == "src.agent_orchestrator":
            raise RuntimeError("boom")
        return types.SimpleNamespace(__name__=name)

    monkeypatch.setattr(container_mod.importlib, "import_module", _import)

    out = container_mod.initialize_vo3lkr()
    assert out is c
    assert [m.__name__ for m in c.wired_modules] == ["src.shared_state"]


def test_initialize_vo3lkr_does_not_wire_when_all_imports_fail(monkeypatch):
    c = _ContainerStub()
    monkeypatch.setattr(container_mod, "AppContainer", lambda: c)
    monkeypatch.setattr(container_mod.importlib, "import_module", lambda _name: (_ for _ in ()).throw(ImportError("x")))

    out = container_mod.initialize_vo3lkr()
    assert out is c
    assert c.wired_modules is None
