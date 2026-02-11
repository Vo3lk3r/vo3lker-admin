from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from src import governance_actions


@dataclass
class _Metrics:
    cache_hit_rate: float = 100.0


@dataclass
class _BudgetStatus:
    used: int
    limit: int


class _FakeHasher:
    def __init__(self, entries: int = 0, max_entries: int = 1000):
        self._entries = entries
        self.max_entries = max_entries
        self.cleared = False

    def stats(self) -> dict[str, int]:
        return {"entries": self._entries}

    def clear(self) -> None:
        self.cleared = True
        self._entries = 0


class _FakeBudget:
    def __init__(self, used: int, limit: int):
        self._status = _BudgetStatus(used=used, limit=limit)
        self.new_limit: int | None = None

    def get_status(self) -> _BudgetStatus:
        return self._status

    def set_limit(self, value: int) -> None:
        self.new_limit = value


def test_optimize_cache_clears_when_critically_low(monkeypatch, tmp_path: Path) -> None:
    fake_hasher = _FakeHasher(entries=80, max_entries=1000)
    monkeypatch.setattr(governance_actions, "get_cached_hasher", lambda: fake_hasher)

    handler = governance_actions.GovernanceActionHandler()
    handler.log_path = tmp_path / "governance_actions.jsonl"
    action = handler._optimize_cache(_Metrics(cache_hit_rate=5.0))

    assert action == "CACHE_CLEARED (Critical low hit rate)"
    assert fake_hasher.cleared is True


def test_optimize_cache_resizes_with_cap(monkeypatch, tmp_path: Path) -> None:
    fake_hasher = _FakeHasher(entries=10, max_entries=80_000)
    monkeypatch.setattr(governance_actions, "get_cached_hasher", lambda: fake_hasher)

    handler = governance_actions.GovernanceActionHandler()
    handler.log_path = tmp_path / "governance_actions.jsonl"
    action = handler._optimize_cache(_Metrics(cache_hit_rate=50.0))

    assert action == "CACHE_RESIZED (80000 -> 100000)"
    assert fake_hasher.max_entries == 100_000


def test_adjust_token_limits_throttles(monkeypatch, tmp_path: Path) -> None:
    fake_hasher = _FakeHasher()
    fake_budget = _FakeBudget(used=900, limit=1000)
    monkeypatch.setattr(governance_actions, "get_cached_hasher", lambda: fake_hasher)
    monkeypatch.setattr(governance_actions, "get_token_budget", lambda: fake_budget)

    handler = governance_actions.GovernanceActionHandler()
    handler.log_path = tmp_path / "governance_actions.jsonl"
    action = handler._adjust_token_limits(_Metrics())

    assert action == "TOKEN_THROTTLING_ACTIVE (Limit reduced to 800)"
    assert fake_budget.new_limit == 800


def test_adjust_token_limits_informational(monkeypatch, tmp_path: Path) -> None:
    fake_hasher = _FakeHasher()
    fake_budget = _FakeBudget(used=100, limit=1000)
    monkeypatch.setattr(governance_actions, "get_cached_hasher", lambda: fake_hasher)
    monkeypatch.setattr(governance_actions, "get_token_budget", lambda: fake_budget)

    handler = governance_actions.GovernanceActionHandler()
    handler.log_path = tmp_path / "governance_actions.jsonl"
    action = handler._adjust_token_limits(_Metrics())

    assert action == "TOKEN_USAGE_LOGGED (Informational)"
    assert fake_budget.new_limit is None


def test_handle_violations_logs_actions(monkeypatch, tmp_path: Path) -> None:
    fake_hasher = _FakeHasher(entries=100, max_entries=1000)
    fake_budget = _FakeBudget(used=900, limit=1000)
    monkeypatch.setattr(governance_actions, "get_cached_hasher", lambda: fake_hasher)
    monkeypatch.setattr(governance_actions, "get_token_budget", lambda: fake_budget)

    handler = governance_actions.GovernanceActionHandler()
    handler.log_path = tmp_path / "governance_actions.jsonl"

    actions = handler.handle_violations(
        violations=["CACHE_HIT_RATE_LOW", "TOKEN_USAGE_HIGH", "HASHING_RATIO_HIGH", "P95_REGRESSION"],
        metrics=_Metrics(cache_hit_rate=5.0),
    )

    assert "CACHE_CLEARED (Critical low hit rate)" in actions
    assert any(a.startswith("TOKEN_THROTTLING_ACTIVE") for a in actions)
    assert "HASHING_OPTIMIZATION_SUGGESTED" in actions
    assert "P95_MONITORING_ACTIVE" in actions

    lines = handler.log_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    payload = json.loads(lines[0])
    assert payload["violations"] == ["CACHE_HIT_RATE_LOW", "TOKEN_USAGE_HIGH", "HASHING_RATIO_HIGH", "P95_REGRESSION"]
    assert payload["actions"] == actions
