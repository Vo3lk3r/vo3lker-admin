"""End-to-end test for parallel orchestration idempotency."""

from __future__ import annotations

import time

from src.orchestrator.contracts import AgentInput, AgentResult, ExitCode
from src.orchestrator.runner import run_agents_parallel


class E2EAgent:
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


def test_parallel_idempotent_rerun(tmp_path) -> None:
    agents = [
        E2EAgent("agent-1", "first/output.txt", "alpha"),
        E2EAgent("agent-2", "second/output.txt", "beta"),
    ]

    first = run_agents_parallel(
        agents=agents,
        case_id="CASE-002",
        payload={"gamma": 3},
        out_dir=tmp_path,
    )
    second = run_agents_parallel(
        agents=agents,
        case_id="CASE-002",
        payload={"gamma": 3},
        out_dir=tmp_path,
    )

    first_reused = [artifact.reused for artifact in first.all_artifacts()]
    second_reused = [artifact.reused for artifact in second.all_artifacts()]

    assert first_reused == [False, False]
    assert second_reused == [True, True]

    files = sorted(
        path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*") if path.is_file()
    )
    assert files == [
        "first/output.txt",
        "first/output.txt.meta.json",
        "second/output.txt",
        "second/output.txt.meta.json",
    ]
