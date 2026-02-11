from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from src.memory.mesh_sync import MemoryMeshSync


class _MemoryStub:
    def __init__(self, search_results=None):
        self._search_results = search_results or []
        self.added = []

    def search(self, query: str, limit: int = 50):
        if query == "type: meta_insight":
            return self._search_results
        return []

    async def add(self, content: str, metadata: dict):
        self.added.append((content, metadata))


@pytest.mark.asyncio
async def test_export_meta_insights_skips_invalid_items(monkeypatch, tmp_path):
    memory = _MemoryStub(
        [
            SimpleNamespace(content="alpha", metadata={"k": "v"}),
            SimpleNamespace(content="", metadata={"x": 1}),
            SimpleNamespace(content="beta", metadata="bad"),
        ]
    )
    monkeypatch.setattr("src.memory.mesh_sync.get_memory_manager", lambda: memory)
    monkeypatch.setenv("VO3LK3R_INSTANCE_ID", "nodeA")

    sync = MemoryMeshSync(mesh_dir=str(tmp_path / "mesh"))
    await sync.export_meta_insights()

    out = tmp_path / "mesh" / "insights_nodeA.json"
    data = json.loads(out.read_text(encoding="utf-8"))
    assert len(data) == 2
    assert data[0]["content"] == "alpha"
    assert data[1]["metadata"] == {}


@pytest.mark.asyncio
async def test_import_mesh_insights_skips_invalid_payload(monkeypatch, tmp_path):
    memory = _MemoryStub()
    monkeypatch.setattr("src.memory.mesh_sync.get_memory_manager", lambda: memory)
    monkeypatch.setenv("VO3LK3R_INSTANCE_ID", "nodeA")
    mesh_dir = tmp_path / "mesh"
    mesh_dir.mkdir(parents=True, exist_ok=True)
    (mesh_dir / "insights_nodeB.json").write_text(
        json.dumps([{"content": "hello", "metadata": {"m": 1}, "origin": "nodeB"}, {"bad": "x"}, "oops"]),
        encoding="utf-8",
    )
    (mesh_dir / "insights_nodeC.json").write_text("{bad-json", encoding="utf-8")

    sync = MemoryMeshSync(mesh_dir=str(mesh_dir))
    await sync.import_mesh_insights()

    assert len(memory.added) == 1
    assert memory.added[0][0] == "hello"
    assert memory.added[0][1]["synced_from"] == "nodeB"
