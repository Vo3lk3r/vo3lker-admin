"""Tests for deterministic parallel orchestration."""

from __future__ import annotations

import time
from pathlib import Path

from src.orchestrator.contracts import AgentInput, AgentResult, ExitCode
from src.orchestrator.runner import run_agents_parallel


class SimpleAgent:
    def __init__(self, agent_id: str, artifact_path: str, payload: str) -> None:
        self.agent_id = agent_id
        self._artifact_path = artifact_path
        self._payload = payload

    def __call__(self, agent_input: AgentInput) -> AgentResult:
        start = time.monotonic()
        artifact = agent_input.write_artifact(self._artifact_path, self._payload)
        duration_ms = int((time.monotonic() - start) * 1000)
        return AgentResult(
            agent_id=self.agent_id,
            exit_code=int(ExitCode.SUCCESS),
            status="ok",
            duration_ms=duration_ms,
            artifacts=(artifact,),
            errors=(),
        )


def test_parallel_results_are_deterministic(tmp_path) -> None:
    agents = [
        SimpleAgent("agent-b", "b/output.txt", "payload-b"),
        SimpleAgent("agent-a", "a/output.txt", "payload-a"),
    ]

    result = run_agents_parallel(
        agents=agents,
        case_id="CASE-001",
        payload={"alpha": 1, "beta": 2},
        out_dir=tmp_path,
    )

    agent_ids = [res.agent_id for res in result.agent_results]
    assert agent_ids == ["agent-a", "agent-b"]
    artifact_paths = [Path(artifact.path).as_posix() for artifact in result.all_artifacts()]
    assert artifact_paths == ["a/output.txt", "b/output.txt"]
    assert result.exit_code == 0
