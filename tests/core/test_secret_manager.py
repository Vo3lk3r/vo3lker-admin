from __future__ import annotations

import pytest

from src.security.secret_manager import SecretManager


class _FakeKVv2:
    def __init__(self, response=None):
        self.response = response
        self.write_calls = []

    def read_secret_version(self, **_kwargs):
        return self.response

    def create_or_update_secret(self, **kwargs):
        self.write_calls.append(kwargs)


class _FakeSecrets:
    def __init__(self, response=None):
        self.kv = type("KV", (), {"v2": _FakeKVv2(response=response)})()


class _FakeClient:
    def __init__(self, response=None):
        self.secrets = _FakeSecrets(response=response)


def _manager(backend: str, client=None) -> SecretManager:
    m = object.__new__(SecretManager)
    m.backend = backend
    m.vault_url = "http://vault:8200"
    m.token = "token"
    m.client = client
    return m


def test_get_secret_rejects_invalid_lookup_payload():
    mgr = _manager("env")
    assert mgr.get_secret(path="", key="x") is None
    assert mgr.get_secret(path="path", key="") is None
    assert mgr.get_secret(path=None, key="x") is None  # type: ignore[arg-type]


def test_get_secret_reads_env_fallback(monkeypatch: pytest.MonkeyPatch):
    mgr = _manager("env")
    monkeypatch.setenv("APP_API_KEY", "secret123")
    assert mgr.get_secret(path="app", key="api_key") == "secret123"


def test_get_secret_handles_malformed_vault_response_and_falls_back(monkeypatch: pytest.MonkeyPatch):
    mgr = _manager("vault", client=_FakeClient(response={"bad": "shape"}))
    monkeypatch.setenv("SERVICE_TOKEN", "fallback")
    assert mgr.get_secret(path="service", key="token") == "fallback"


def test_set_secret_guards_invalid_inputs_and_writes_valid_dict():
    client = _FakeClient(response={})
    mgr = _manager("vault", client=client)

    mgr.set_secret(path="", secrets={"a": 1})
    mgr.set_secret(path="x", secrets=["bad"])  # type: ignore[arg-type]
    assert client.secrets.kv.v2.write_calls == []

    mgr.set_secret(path="x", secrets={"a": 1}, mount_point="custom")
    assert len(client.secrets.kv.v2.write_calls) == 1
    assert client.secrets.kv.v2.write_calls[0]["path"] == "x"
    assert client.secrets.kv.v2.write_calls[0]["mount_point"] == "custom"
