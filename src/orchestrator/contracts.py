"""Contracts for deterministic orchestration outputs."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from enum import Enum, IntEnum


class ExitCode(IntEnum):
    """Exit codes aligned with repo error framework."""

    SUCCESS = 0
    UNKNOWN = 1
    CONFIG = 2
    VALIDATION = 3
    INTEGRITY = 4
    RUNTIME = 5
    COMPLIANCE = 6
    IO = 7
    STATE = 8
    AGENT_FAILURE = 10


class ErrorCategory(str, Enum):
    """Categorized error types for deterministic reporting."""

    CONFIG = "config"
    VALIDATION = "validation"
    INTEGRITY = "integrity"
    RUNTIME = "runtime"
    COMPLIANCE = "compliance"
    IO = "io"
    STATE = "state"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class ErrorInfo:
    category: ErrorCategory
    message: str
    detail: str | None = None


@dataclass(frozen=True, slots=True)
class ArtifactInfo:
    path: str
    sha256: str
    bytes: int
    reused: bool = False


ArtifactWriter = Callable[[str, bytes | str], ArtifactInfo]


@dataclass(frozen=True, slots=True)
class AgentInput:
    case_id: str
    payload: dict
    out_dir: str
    trace_id: str
    write_artifact: ArtifactWriter


@dataclass(frozen=True, slots=True)
class AgentResult:
    agent_id: str
    exit_code: int
    status: str
    duration_ms: int
    artifacts: tuple[ArtifactInfo, ...] = field(default_factory=tuple)
    errors: tuple[ErrorInfo, ...] = field(default_factory=tuple)


@dataclass(frozen=True, slots=True)
class OrchestratorResult:
    case_id: str
    trace_id: str
    duration_ms: int
    exit_code: int
    agent_results: tuple[AgentResult, ...] = field(default_factory=tuple)
    errors: tuple[ErrorInfo, ...] = field(default_factory=tuple)

    def all_artifacts(self) -> tuple[ArtifactInfo, ...]:
        artifacts: list[ArtifactInfo] = []
        for result in self.agent_results:
            artifacts.extend(result.artifacts)
        artifacts.sort(key=lambda item: item.path)
        return tuple(artifacts)


AgentCallable = Callable[[AgentInput], AgentResult]
AgentCollection = Iterable[AgentCallable]
