from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import pytest

from src.optimization.recursive_evolution import RecursiveEvolutionEngine


@dataclass
class _MemoryItem:
    metadata: dict


class _FakeMemory:
    def __init__(self, search_items=None, context="No relevant context found."):
        self._search_items = search_items or []
        self._context = context

    def search(self, query: str, limit: int = 20):
        return self._search_items

    def retrieve_context(self, query: str, limit: int = 5):
        return self._context


class _FakePromptOptimizer:
    def __init__(self, suggestion=None, apply_ok=True):
        self.suggestion = suggestion
        self.apply_ok = apply_ok
        self.optimize_calls = []
        self.apply_calls = []

    async def optimize_agent_prompt(self, agent_id: str, feedback: str):
        self.optimize_calls.append((agent_id, feedback))
        return self.suggestion

    def apply_optimization(self, agent_id: str, new_prompt: str):
        self.apply_calls.append((agent_id, new_prompt))
        return self.apply_ok


def _new_engine(tmp_path: Path) -> RecursiveEvolutionEngine:
    engine = RecursiveEvolutionEngine.__new__(RecursiveEvolutionEngine)
    engine.llm = None
    engine.prompt_optimizer = _FakePromptOptimizer()
    engine.memory = _FakeMemory()
    engine.trace_dir = tmp_path / "traces"
    engine.evolution_history_file = tmp_path / "promptops" / "evolution_history.json"
    engine._ensure_history_file()
    return engine


def test_ensure_history_file_creates_default(tmp_path: Path):
    engine = _new_engine(tmp_path)
    payload = json.loads(engine.evolution_history_file.read_text(encoding="utf-8"))
    assert payload == {"evolution_cycles": []}


def test_load_recent_traces_groups_llm_calls_and_ignores_bad_files(tmp_path: Path):
    engine = _new_engine(tmp_path)
    engine.trace_dir.mkdir(parents=True, exist_ok=True)

    (engine.trace_dir / "trace_valid.json").write_text(
        json.dumps(
            {
                "agent_id": "fallback_agent",
                "steps": [
                    {"type": "llm_call", "status": "success", "metadata": {"agent_id": "agent_a"}},
                    {"type": "tool_call", "status": "success"},
                    {"type": "llm_call", "status": "failure", "metadata": "bad-metadata"},
                ],
            }
        ),
        encoding="utf-8",
    )
    (engine.trace_dir / "trace_invalid.json").write_text("{broken json", encoding="utf-8")

    traces = engine._load_recent_traces()
    assert "agent_a" in traces
    assert "fallback_agent" in traces
    assert len(traces["agent_a"]) == 1
    assert len(traces["fallback_agent"]) == 1


@pytest.mark.asyncio
async def test_identify_low_performers_from_memory_and_traces(tmp_path: Path):
    engine = _new_engine(tmp_path)
    engine.memory = _FakeMemory(search_items=[_MemoryItem(metadata={"agent_id": "mem_agent"})])

    traces = {
        "trace_agent": [
            {"status": "failure", "metadata": {"retry_count": 1}},
            {"status": "success", "metadata": {"retry_count": "2"}},
        ]
    }
    out = await engine._identify_low_performers(traces)
    assert set(out) == {"mem_agent", "trace_agent"}


@pytest.mark.asyncio
async def test_run_evolution_cycle_applies_and_records(tmp_path: Path):
    engine = _new_engine(tmp_path)
    engine.memory = _FakeMemory(context="Memory says improve response style.")
    engine.prompt_optimizer = _FakePromptOptimizer(
        suggestion={"optimized_prompt": "new prompt", "analysis": "improve clarity", "changes_made": ["rewrite"]}
    )

    result = await engine.run_evolution_cycle(agent_ids=["agent_x"])
    assert result["status"] == "completed"
    assert result["optimized_agents"][0]["agent_id"] == "agent_x"
    assert engine.prompt_optimizer.apply_calls == [("agent_x", "new prompt")]

    history = json.loads(engine.evolution_history_file.read_text(encoding="utf-8"))
    assert len(history["evolution_cycles"]) == 1
    assert history["evolution_cycles"][0]["agent_id"] == "agent_x"


def test_record_evolution_recovers_from_invalid_history_shape(tmp_path: Path):
    engine = _new_engine(tmp_path)
    engine.evolution_history_file.write_text(json.dumps({"evolution_cycles": {}}), encoding="utf-8")
    engine._record_evolution("agent_z", {"analysis": "x", "changes_made": []})
    payload = json.loads(engine.evolution_history_file.read_text(encoding="utf-8"))
    assert isinstance(payload["evolution_cycles"], list)
    assert payload["evolution_cycles"][0]["agent_id"] == "agent_z"
