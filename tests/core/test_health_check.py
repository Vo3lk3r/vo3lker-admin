from __future__ import annotations

import sys
from types import SimpleNamespace

from src import health_check


class _Response:
    def __init__(self, status_code=200, payload=None):
        self.status_code = status_code
        self._payload = payload if payload is not None else {}

    def json(self):
        return self._payload


def _install_memory_manager(monkeypatch, manager_obj):
    module = SimpleNamespace(get_memory_manager=lambda: manager_obj)
    monkeypatch.setitem(sys.modules, "src.memory.manager", module)


def test_check_ollama_handles_unexpected_payload(monkeypatch):
    monkeypatch.setattr("httpx.get", lambda *args, **kwargs: _Response(payload=[]))
    assert health_check.check_ollama() is True


def test_check_ollama_extracts_model_names_safely(monkeypatch):
    payload = {"models": [{"name": "mistral:latest"}, {"bad": "x"}, "oops"]}
    monkeypatch.setattr("httpx.get", lambda *args, **kwargs: _Response(payload=payload))
    assert health_check.check_ollama() is True


def test_check_health_fails_when_vector_store_missing(monkeypatch, tmp_path):
    monkeypatch.setenv("VO3LK3R_REPO_ROOT", str(tmp_path))
    _install_memory_manager(monkeypatch, SimpleNamespace())
    monkeypatch.setattr(health_check, "check_ollama", lambda: True)
    assert health_check.check_health() is False


def test_check_health_success(monkeypatch, tmp_path):
    monkeypatch.setenv("VO3LK3R_REPO_ROOT", str(tmp_path))
    manager = SimpleNamespace(vector_store=SimpleNamespace(count=lambda: 3))
    _install_memory_manager(monkeypatch, manager)
    monkeypatch.setattr(health_check, "check_ollama", lambda: True)
    assert health_check.check_health() is True
