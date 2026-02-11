from __future__ import annotations

import json

import pytest

from src.memory import knowledge_graph


class _FakeLLM:
    def __init__(self, response):
        self._response = response
        self.called = False

    async def generate_async(self, **kwargs):
        self.called = True
        return self._response


def _reset_singletons() -> None:
    knowledge_graph.KnowledgeGraph._instance = None
    knowledge_graph._graph = None


@pytest.fixture(autouse=True)
def reset_graph_singletons(monkeypatch: pytest.MonkeyPatch):
    _reset_singletons()
    monkeypatch.delenv("VO3LK3R_TEST_MODE", raising=False)
    yield
    _reset_singletons()


@pytest.mark.asyncio
async def test_extract_skips_in_test_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_llm = _FakeLLM({"content": json.dumps({"entities": [], "relations": []})})
    monkeypatch.setenv("VO3LK3R_TEST_MODE", "1")
    monkeypatch.setattr(knowledge_graph, "LLMClient", lambda **kwargs: fake_llm)

    graph = knowledge_graph.KnowledgeGraph()
    await graph.extract_from_text("x", "AgentA")

    assert fake_llm.called is False
    assert graph.entities == {}
    assert graph.relations == []


@pytest.mark.asyncio
async def test_extract_populates_entities_and_relations(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = {
        "entities": [{"id": "e1", "label": "Person", "name": "Volker", "properties": {"role": "dev"}}],
        "relations": [{"source": "e1", "target": "e2", "type": "USES", "properties": {"confidence": 0.9}}],
    }
    fake_llm = _FakeLLM({"content": json.dumps(payload)})
    monkeypatch.setattr(knowledge_graph, "LLMClient", lambda **kwargs: fake_llm)
    monkeypatch.setattr(knowledge_graph, "render", lambda template, **kwargs: f"{template}:{kwargs.get('text', '')}")

    graph = knowledge_graph.KnowledgeGraph()
    await graph.extract_from_text("sample", "AgentA")

    assert fake_llm.called is True
    assert "e1" in graph.entities
    assert graph.entities["e1"].label == "Person"
    assert graph.entities["e1"].properties["name"] == "Volker"
    assert graph.entities["e1"].source_agent == "AgentA"
    assert len(graph.relations) == 1
    assert graph.relations[0].relation_type == "USES"


@pytest.mark.asyncio
async def test_extract_ignores_non_object_payload(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_llm = _FakeLLM({"content": "[]"})
    monkeypatch.setattr(knowledge_graph, "LLMClient", lambda **kwargs: fake_llm)
    monkeypatch.setattr(knowledge_graph, "render", lambda template, **kwargs: "msg")

    graph = knowledge_graph.KnowledgeGraph()
    await graph.extract_from_text("sample", "AgentA")

    assert graph.entities == {}
    assert graph.relations == []


def test_related_entities_and_dump(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_llm = _FakeLLM({"content": "{}"})
    monkeypatch.setattr(knowledge_graph, "LLMClient", lambda **kwargs: fake_llm)

    graph = knowledge_graph.KnowledgeGraph()
    graph.entities["a"] = knowledge_graph.Entity(id="a", label="A")
    graph.entities["b"] = knowledge_graph.Entity(id="b", label="B")
    graph.relations.append(knowledge_graph.Relation(source_id="a", target_id="b", relation_type="LINKS_TO"))

    related_a = graph.get_related_entities("a")
    related_b = graph.get_related_entities("b")
    dump = graph.dump_graph()

    assert related_a == [{"type": "outgoing", "relation": "LINKS_TO", "target": "b"}]
    assert related_b == [{"type": "incoming", "relation": "LINKS_TO", "source": "a"}]
    assert "entities" in dump and "relations" in dump
    assert dump["entities"]["a"]["label"] == "A"
    assert dump["relations"][0]["type"] == "LINKS_TO"
