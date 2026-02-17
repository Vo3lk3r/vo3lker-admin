from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from src import llm_cache


@pytest.fixture
def cache_settings(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    cache_path = tmp_path / "llm_cache.json"
    settings_stub = SimpleNamespace(llm_cache_path=cache_path, llm_cache_semantic_enabled=False)
    monkeypatch.setattr("src.config.settings", settings_stub)
    return cache_path


def test_generate_key_ignores_sensitive_kwargs(cache_settings: Path) -> None:
    cache = llm_cache.LLMCache(cache_path=cache_settings, auto_save=False, enable_semantic=False)
    key1 = cache.generate_key("sys", "user", "gpt-x", temperature=0.1, api_key="secret-a")
    key2 = cache.generate_key("sys", "user", "gpt-x", temperature=0.1, api_key="secret-b")
    key3 = cache.generate_key("sys", "user", "gpt-x", temperature=0.1, base_url="http://example")
    assert key1 == key2
    assert key1 == key3


def test_put_get_hit_and_miss_counters(cache_settings: Path) -> None:
    cache = llm_cache.LLMCache(cache_path=cache_settings, auto_save=False, enable_semantic=False)
    key = cache.generate_key("sys", "hello", "gpt")
    cache.put(key, "world", "sys", "hello")
    assert cache.get(key) == "world"
    assert cache.hits == 1
    assert cache.get("missing") is None
    assert cache.misses == 1


def test_save_respects_max_entries(cache_settings: Path) -> None:
    cache = llm_cache.LLMCache(cache_path=cache_settings, auto_save=False, enable_semantic=False, max_entries=2)
    cache.put("k1", "r1")
    cache.put("k2", "r2")
    cache.put("k3", "r3")
    cache.save()

    payload = json.loads(cache_settings.read_text(encoding="utf-8"))
    entries = payload["entries"]
    assert set(entries.keys()) == {"k2", "k3"}


def test_load_filters_invalid_entries(cache_settings: Path) -> None:
    cache_settings.write_text(
        json.dumps(
            {
                "entries": {
                    "ok": {"response": "value", "timestamp": 1},
                    "bad1": {"timestamp": 2},
                    "bad2": "not-a-dict",
                },
                "stats": {"hits": "3", "semantic_hits": None, "misses": 1},
            }
        ),
        encoding="utf-8",
    )
    cache = llm_cache.LLMCache(cache_path=cache_settings, auto_save=False, enable_semantic=False)
    assert list(cache._cache.keys()) == ["ok"]
    assert cache.hits == 3
    assert cache.semantic_hits == 0
    assert cache.misses == 1


def test_get_does_not_crash_on_invalid_cached_entry(cache_settings: Path) -> None:
    cache = llm_cache.LLMCache(cache_path=cache_settings, auto_save=False, enable_semantic=False)
    cache._cache["broken"] = {"timestamp": 123}
    assert cache.get("broken") is None
    assert cache.misses == 1
