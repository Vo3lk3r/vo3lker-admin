from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.optimization.prompt_optimizer import PromptOptimizer


class _FakeLLM:
    def __init__(self, available=True, response=None):
        self._available = available
        self._response = response if response is not None else {"content": '{"optimized_prompt":"x"}'}
        self.calls = 0

    def is_available(self):
        return self._available

    async def generate_async(self, **kwargs):
        self.calls += 1
        return self._response


def _write_prompts(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


@pytest.mark.asyncio
async def test_optimize_agent_prompt_handles_missing_text(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    prompts_path = tmp_path / "prompts.json"
    _write_prompts(prompts_path, {"prompts": [{"id": "agent_a"}]})
    llm = _FakeLLM(response={"content": '{"optimized_prompt":"new text","analysis":"ok"}'})
    opt = PromptOptimizer(llm=llm)
    opt.prompts_file = prompts_path
    monkeypatch.setattr("src.optimization.prompt_optimizer.render", lambda template, **kwargs: template)

    out = await opt.optimize_agent_prompt("agent_a", "feedback")
    assert out and out["optimized_prompt"] == "new text"


@pytest.mark.asyncio
async def test_optimize_agent_prompt_returns_none_for_invalid_json(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    prompts_path = tmp_path / "prompts.json"
    _write_prompts(prompts_path, {"prompts": [{"id": "agent_a", "text": "old"}]})
    llm = _FakeLLM(response={"content": "not-json"})
    opt = PromptOptimizer(llm=llm)
    opt.prompts_file = prompts_path
    monkeypatch.setattr("src.optimization.prompt_optimizer.render", lambda template, **kwargs: template)

    out = await opt.optimize_agent_prompt("agent_a", "feedback")
    assert out is None


def test_apply_optimization_handles_broken_metadata_and_history(tmp_path: Path):
    prompts_path = tmp_path / "prompts.json"
    _write_prompts(
        prompts_path,
        {
            "prompts": [
                {
                    "id": "agent_a",
                    "text": "old prompt",
                    "metadata": {"version": "2.3", "history": "broken"},
                }
            ]
        },
    )
    opt = PromptOptimizer(llm=_FakeLLM())
    opt.prompts_file = prompts_path

    assert opt.apply_optimization("agent_a", "new prompt") is True
    data = json.loads(prompts_path.read_text(encoding="utf-8"))
    updated = data["prompts"][0]
    assert updated["text"] == "new prompt"
    assert updated["metadata"]["version"] == "2.4"
    assert isinstance(updated["metadata"]["history"], list)
    assert updated["metadata"]["history"][0]["version"] == "2.3"


def test_apply_optimization_rejects_invalid_prompts_shape(tmp_path: Path):
    prompts_path = tmp_path / "prompts.json"
    _write_prompts(prompts_path, {"prompts": {"id": "agent_a"}})
    opt = PromptOptimizer(llm=_FakeLLM())
    opt.prompts_file = prompts_path
    assert opt.apply_optimization("agent_a", "x") is False
