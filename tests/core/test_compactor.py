from __future__ import annotations

import pytest

from src.memory.compactor import MemoryCompactor


def test_compactor_threshold_normalization():
    assert MemoryCompactor(threshold="bad").threshold == 10000
    assert MemoryCompactor(threshold=-5).threshold == 1


@pytest.mark.asyncio
async def test_check_and_compact_triggers_when_count_exceeds_threshold(monkeypatch):
    compactor = MemoryCompactor(threshold=10)
    monkeypatch.setattr(compactor, "_get_current_count", lambda: 12)
    called = {"count": 0}

    async def _run():
        called["count"] += 1

    monkeypatch.setattr(compactor, "run_compaction", _run)
    await compactor.check_and_compact()
    assert called["count"] == 1


@pytest.mark.asyncio
async def test_check_and_compact_handles_bad_count(monkeypatch):
    compactor = MemoryCompactor(threshold=10)
    monkeypatch.setattr(compactor, "_get_current_count", lambda: (_ for _ in ()).throw(RuntimeError("x")))
    called = {"count": 0}

    async def _run():
        called["count"] += 1

    monkeypatch.setattr(compactor, "run_compaction", _run)
    await compactor.check_and_compact()
    assert called["count"] == 0


@pytest.mark.asyncio
async def test_run_compaction_skips_when_already_running():
    compactor = MemoryCompactor(threshold=10)
    compactor.is_running = True
    await compactor.run_compaction()
    assert compactor.is_running is True
