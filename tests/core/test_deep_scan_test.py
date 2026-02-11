from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.training import deep_scan_test as mod


def test_to_jsonable_handles_objects():
    value = {"x": SimpleNamespace(a=1), "y": [SimpleNamespace(b=2)]}
    out = mod._to_jsonable(value)
    assert out == {"x": {"a": 1}, "y": [{"b": 2}]}


@pytest.mark.asyncio
async def test_run_deep_scan_wraps_non_dict_result(monkeypatch, tmp_path: Path):
    class _Orchestrator:
        async def run_workflow(self, payload):
            return ["ok"]

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(mod, "configure_logging", lambda: None)
    monkeypatch.setattr(mod, "get_multi_swarm_orchestrator", lambda: _Orchestrator())

    await mod.run_deep_scan()

    out_path = tmp_path / "output" / "deep_scan_result.json"
    assert out_path.exists()
    payload = json.loads(out_path.read_text(encoding="utf-8"))
    assert payload["status"] == "unknown"
    assert payload["result"] == ["ok"]
