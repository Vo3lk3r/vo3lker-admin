from __future__ import annotations

import pytest

from src.utils.model_tiering import ModelTieringEngine


class _LLMStub:
    def __init__(self, model: str):
        self.model = model
        self.calls = []

    async def generate_async(self, **kwargs):
        self.calls.append(kwargs)
        return {"content": "ok", "model": self.model}


def test_select_llm_handles_non_string_and_overload(monkeypatch):
    monkeypatch.setattr("src.utils.model_tiering.LLMClient", lambda model: _LLMStub(model))
    engine = ModelTieringEngine()
    assert engine.select_llm(None).model == "qwen2.5-coder:1.5b-base"
    assert engine.select_llm("anything", system_overloaded=True).model == "qwen2.5-coder:1.5b-base"


def test_select_llm_routes_complex_and_long_tasks(monkeypatch):
    monkeypatch.setattr("src.utils.model_tiering.LLMClient", lambda model: _LLMStub(model))
    engine = ModelTieringEngine()
    assert engine.select_llm("Need security review").model == "llama3.1:8b"
    assert engine.select_llm("x" * 501).model == "llama3.1:8b"


@pytest.mark.asyncio
async def test_generate_smart_normalizes_prompts(monkeypatch):
    monkeypatch.setattr("src.utils.model_tiering.LLMClient", lambda model: _LLMStub(model))
    engine = ModelTieringEngine()
    out = await engine.generate_smart(None, None, max_tokens=5)
    assert out["content"] == "ok"
