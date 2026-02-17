from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.optimization.prompt_evolution import PromptEvolutionEngine


def _mk_engine() -> PromptEvolutionEngine:
    # Build a lightweight engine for unit tests without heavy __init__ wiring.
    return object.__new__(PromptEvolutionEngine)


def test_load_recent_traces_skips_invalid_shapes(tmp_path: Path):
    trace_dir = tmp_path / "traces"
    trace_dir.mkdir(parents=True, exist_ok=True)

    (trace_dir / "trace_ok.json").write_text(
        json.dumps(
            {
                "steps": [
                    {"type": "llm_call", "metadata": {"prompt_id": "a"}, "status": "failure"},
                    {"type": "llm_call", "metadata": {"prompt_id": "a"}, "status": "success"},
                    {"type": "llm_call", "metadata": {"prompt_id": "b"}, "status": "success"},
                ]
            }
        ),
        encoding="utf-8",
    )
    (trace_dir / "trace_bad_steps.json").write_text(json.dumps({"steps": "oops"}), encoding="utf-8")
    (trace_dir / "trace_bad_root.json").write_text(json.dumps(["not-an-object"]), encoding="utf-8")
    (trace_dir / "trace_invalid.json").write_text("{", encoding="utf-8")

    engine = _mk_engine()
    engine.trace_dir = trace_dir

    out = engine._load_recent_traces()
    assert set(out.keys()) == {"a", "b"}
    assert len(out["a"]) == 2
    assert len(out["b"]) == 1


def test_analyze_performance_handles_non_numeric_retry_counts():
    engine = _mk_engine()
    traces = {
        "candidate_failure": [
            {"status": "failure", "metadata": {"retry_count": "1"}},
            {"status": "success", "metadata": {"retry_count": "NaN?"}},
            {"status": "success", "metadata": {"retry_count": 0}},
        ],
        "candidate_retries": [
            {"status": "success", "metadata": {"retry_count": 2}},
            {"status": "success", "metadata": {"retry_count": 1}},
        ],
        "healthy": [
            {"status": "success", "metadata": {"retry_count": 0}},
            {"status": "success", "metadata": {"retry_count": 0}},
        ],
    }

    candidates = engine._analyze_performance(traces)
    assert "candidate_failure" in candidates
    assert "candidate_retries" in candidates
    assert "healthy" not in candidates


class _FakeEvolver:
    def __init__(self, result):
        self.result = result
        self.calls = 0

    async def run(self, payload):
        self.calls += 1
        return self.result


class _FakeOptimizer:
    def __init__(self):
        self.calls = []

    def apply_optimization(self, prompt_id: str, text: str):
        self.calls.append((prompt_id, text))
        return True


@pytest.mark.asyncio
async def test_evolve_prompt_rejects_invalid_optimized_prompt():
    engine = _mk_engine()
    engine.evolver = _FakeEvolver({"status": "success", "optimized_prompt": ""})
    engine.optimizer = _FakeOptimizer()

    ok = await engine._evolve_prompt(
        "p1",
        [{"status": "failure", "error": "bad", "metadata": {"retry_count": 2}}],
    )
    assert ok is False
    assert engine.optimizer.calls == []


@pytest.mark.asyncio
async def test_evolve_prompt_uses_apply_optimization_fallback():
    engine = _mk_engine()
    engine.evolver = _FakeEvolver({"status": "success", "optimized_prompt": "new prompt"})
    engine.optimizer = _FakeOptimizer()

    ok = await engine._evolve_prompt(
        "p2",
        [{"status": "failure", "error": "timeout"}],
    )
    assert ok is True
    assert engine.optimizer.calls == [("p2", "new prompt")]
