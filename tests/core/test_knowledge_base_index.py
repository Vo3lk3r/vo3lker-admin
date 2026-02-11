from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

from src.knowledge_base import index as kb_mod
from src.knowledge_base.index import KnowledgeBaseIndex


class _FakeStore:
    def __init__(self, query_results=None):
        self._query_results = query_results or []
        self.add_calls = []
        self.deleted = []
        self.cleared = False

    def query(self, *_args, **_kwargs):
        return self._query_results

    def add_documents(self, documents, metadatas=None):
        self.add_calls.append((list(documents), list(metadatas or [])))
        return [f"id-{i}" for i in range(len(documents))]

    def delete(self, ids):
        self.deleted.extend(ids)

    def clear(self):
        self.cleared = True


def _base_settings(tmp_path: Path) -> SimpleNamespace:
    return SimpleNamespace(
        repo_root=tmp_path,
        kb_index_enabled=True,
        kb_disabled_agents=set(),
        kb_allowlist_agents=set(),
        kb_redact_pii=False,
        kb_max_chars=120,
        kb_keyword_fallback_max_files=20,
        kb_classification_map={"default": "public"},
        kb_index_rebuild=False,
        kb_index_max_files=20,
        kb_max_file_bytes=5_000_000,
        kb_store_redacted=False,
        kb_index_chunk_size=200,
        kb_index_chunk_overlap=50,
    )


def test_query_handles_malformed_result_objects(monkeypatch, tmp_path: Path):
    fake_settings = _base_settings(tmp_path)
    monkeypatch.setattr(kb_mod, "settings", fake_settings, raising=False)

    kb_root = tmp_path / "docs" / "knowledge_base"
    kb_root.mkdir(parents=True, exist_ok=True)
    store = _FakeStore(
        query_results=[
            SimpleNamespace(metadata=["bad-shape"], document=123, distance="not-a-float"),
        ]
    )

    index = object.__new__(KnowledgeBaseIndex)
    index.kb_root = kb_root
    index.store = store

    out = index.query("billing", limit=1, agent_name=None)
    assert len(out) == 1
    assert out[0].classification == "public"
    assert out[0].content == "123"
    assert out[0].relevance == 1.0
    assert index.query("billing", limit=0, agent_name=None) == []


def test_load_manifest_rejects_non_dict(monkeypatch, tmp_path: Path):
    fake_settings = _base_settings(tmp_path)
    monkeypatch.setattr(kb_mod, "settings", fake_settings, raising=False)

    index = object.__new__(KnowledgeBaseIndex)
    index.manifest_path = tmp_path / "manifest.json"
    index.manifest_path.write_text(json.dumps(["invalid"]), encoding="utf-8")

    assert index._load_manifest() == {}


def test_ensure_index_normalizes_non_positive_batch_size(monkeypatch, tmp_path: Path):
    fake_settings = _base_settings(tmp_path)
    monkeypatch.setattr(kb_mod, "settings", fake_settings, raising=False)

    kb_root = tmp_path / "docs" / "knowledge_base"
    kb_root.mkdir(parents=True, exist_ok=True)
    source = kb_root / "notes.md"
    source.write_text("alpha beta gamma delta", encoding="utf-8")

    index = object.__new__(KnowledgeBaseIndex)
    index.kb_root = kb_root
    index.index_dir = tmp_path / "kb_index"
    index.index_dir.mkdir(parents=True, exist_ok=True)
    index.manifest_path = index.index_dir / "manifest.json"
    index.store = _FakeStore()
    index._max_chunks = 10
    index._batch_size = 0

    index.ensure_index()

    assert index.store.add_calls, "expected at least one add_documents call"
    manifest = json.loads(index.manifest_path.read_text(encoding="utf-8"))
    rel = str(source.relative_to(tmp_path))
    assert rel in manifest
    assert isinstance(manifest[rel]["ids"], list)
