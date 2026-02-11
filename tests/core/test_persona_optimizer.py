from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.governance.persona_optimizer import PersonaOptimizer


class _FakeLLM:
    def __init__(self, response):
        self.response = response

    async def generate_async(self, **_kwargs):
        return self.response


def _optimizer(response, resonance_history=None, eval_stats=None):
    o = object.__new__(PersonaOptimizer)
    o.llm_client = _FakeLLM(response)
    o.resonance_engine = SimpleNamespace(history=resonance_history if resonance_history is not None else [])
    o.eval_mesh = SimpleNamespace(get_agent_reputation=lambda _name: eval_stats if eval_stats is not None else {})
    o.evolution_history = {}
    return o


@pytest.mark.asyncio
async def test_optimize_persona_handles_malformed_metrics_and_eval():
    metrics = [
        SimpleNamespace(agent_name="a1", tone_score="bad", alignment_score=0.5, sentiment=None),
        SimpleNamespace(agent_name="a1", tone_score=0.8, alignment_score="bad", sentiment="neutral"),
        SimpleNamespace(agent_name="other", tone_score=1.0, alignment_score=1.0, sentiment="pos"),
    ]
    opt = _optimizer({"content": "new prompt"}, resonance_history=metrics, eval_stats="bad-shape")

    out = await opt.optimize_persona(agent_name="a1", current_prompt="old", goal="improve")
    assert out == "new prompt"
    assert len(opt.evolution_history["a1"]) == 1
    assert opt.evolution_history["a1"][0]["metrics"]["eval"] == 0.0


@pytest.mark.asyncio
async def test_optimize_persona_returns_none_for_same_prompt_and_normalizes_history():
    opt = _optimizer({"content": " same "})
    opt.evolution_history["a2"] = "corrupt"

    out = await opt.optimize_persona(agent_name="a2", current_prompt="same", goal="goal")
    assert out is None
    assert opt.evolution_history["a2"] == "corrupt"


@pytest.mark.asyncio
async def test_optimize_persona_handles_non_string_llm_content():
    opt = _optimizer({"content": {"prompt": "x"}})
    out = await opt.optimize_persona(agent_name="a3", current_prompt="", goal="goal", target_style=None)
    assert out == "{'prompt': 'x'}"
    assert len(opt.evolution_history["a3"]) == 1
