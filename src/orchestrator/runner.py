"""Deterministic orchestration runner with idempotent artifact writes."""

from __future__ import annotations

import hashlib
import json
import os
import time
from collections.abc import Iterable
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from .contracts import (
    AgentCallable,
    AgentInput,
    AgentResult,
    ArtifactInfo,
    ErrorCategory,
    ErrorInfo,
    ExitCode,
    OrchestratorResult,
)


def _stable_trace_id(case_id: str, payload: dict) -> str:
    serialized = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(f"{case_id}:{serialized}".encode()).hexdigest()
    return digest[:16]


def _stable_timestamp(timestamp_s: float) -> str:
    return (
        datetime.fromtimestamp(timestamp_s, tz=timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    )


def _sorted_errors(errors: Iterable[ErrorInfo]) -> tuple[ErrorInfo, ...]:
    return tuple(sorted(errors, key=lambda item: (item.category, item.message, item.detail or "")))


@contextmanager
def _file_lock(lock_path: Path, timeout_s: float = 5.0, poll_s: float = 0.05):
    start = time.monotonic()
    fd = None
    while True:
        try:
            fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_RDWR)
            break
        except FileExistsError:
            if time.monotonic() - start >= timeout_s:
                raise TimeoutError(f"Timed out acquiring lock {lock_path}") from None
            time.sleep(poll_s)
    try:
        os.write(fd, str(os.getpid()).encode("utf-8"))
        yield
    finally:
        try:
            os.close(fd)
        finally:
            if lock_path.exists():
                lock_path.unlink()


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with tmp_path.open("wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp_path, path)


def _ensure_within_out_dir(out_dir: Path, target: Path) -> None:
    out_dir_resolved = out_dir.resolve()
    target_resolved = target.resolve()
    if out_dir_resolved not in target_resolved.parents and out_dir_resolved != target_resolved:
        raise ValueError(f"Artifact path {target} escapes out_dir {out_dir}")


def write_artifact(
    out_dir: Path, relative_path: str, data: bytes | str, *, case_id: str, trace_id: str
) -> ArtifactInfo:
    if isinstance(data, str):
        payload = data.encode("utf-8")
    else:
        payload = data

    path = out_dir / relative_path
    _ensure_within_out_dir(out_dir, path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = path.with_suffix(path.suffix + ".lock")

    with _file_lock(lock_path):
        payload_hash = _sha256_bytes(payload)
        if path.exists():
            existing = path.read_bytes()
            if _sha256_bytes(existing) == payload_hash:
                return ArtifactInfo(
                    path=str(path.relative_to(out_dir)), sha256=payload_hash, bytes=len(payload), reused=True
                )
        _atomic_write(path, payload)
        metadata_path = path.with_suffix(path.suffix + ".meta.json")
        mtime = path.stat().st_mtime
        metadata = {
            "case_id": case_id,
            "trace_id": trace_id,
            "path": str(path.relative_to(out_dir)),
            "sha256": payload_hash,
            "bytes": len(payload),
            "written_at": _stable_timestamp(mtime),
        }
        _atomic_write(
            metadata_path,
            json.dumps(metadata, sort_keys=True, separators=(",", ":")).encode("utf-8"),
        )
        return ArtifactInfo(path=str(path.relative_to(out_dir)), sha256=payload_hash, bytes=len(payload), reused=False)


def _agent_name(agent: AgentCallable) -> str:
    return getattr(agent, "agent_id", None) or getattr(agent, "__name__", "agent")


def run_agents_parallel(
    agents: Iterable[AgentCallable],
    case_id: str,
    payload: dict,
    out_dir: str | Path,
    *,
    trace_id: str | None = None,
    max_workers: int | None = None,
) -> OrchestratorResult:
    out_dir_path = Path(out_dir)
    out_dir_path.mkdir(parents=True, exist_ok=True)
    trace = trace_id or _stable_trace_id(case_id, payload)
    start = time.monotonic()

    def bind_writer(agent_id: str):
        def writer(relative_path: str, data: bytes | str) -> ArtifactInfo:
            return write_artifact(out_dir_path, relative_path, data, case_id=case_id, trace_id=trace)

        return writer

    from concurrent.futures import ThreadPoolExecutor, as_completed

    futures = {}
    start_times: dict[str, float] = {}
    results: list[AgentResult] = []
    errors: list[ErrorInfo] = []

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        for agent in agents:
            agent_id = _agent_name(agent)
            agent_input = AgentInput(
                case_id=case_id,
                payload=payload,
                out_dir=str(out_dir_path),
                trace_id=trace,
                write_artifact=bind_writer(agent_id),
            )
            start_times[agent_id] = time.monotonic()
            futures[executor.submit(agent, agent_input)] = agent_id

        for future in as_completed(futures):
            agent_id = futures[future]
            agent_start = start_times.get(agent_id, start)
            try:
                result = future.result()
                artifacts = tuple(sorted(result.artifacts, key=lambda item: item.path))
                errors_tuple = _sorted_errors(result.errors)
                results.append(
                    AgentResult(
                        agent_id=result.agent_id,
                        exit_code=int(result.exit_code),
                        status=result.status,
                        duration_ms=result.duration_ms,
                        artifacts=artifacts,
                        errors=errors_tuple,
                    )
                )
            except Exception as exc:  # noqa: BLE001 - capture agent failure
                duration_ms = int((time.monotonic() - agent_start) * 1000)
                error = ErrorInfo(category=ErrorCategory.RUNTIME, message=str(exc))
                results.append(
                    AgentResult(
                        agent_id=agent_id,
                        exit_code=int(ExitCode.RUNTIME),
                        status="error",
                        duration_ms=duration_ms,
                        artifacts=(),
                        errors=(error,),
                    )
                )
                errors.append(error)

    results.sort(key=lambda item: item.agent_id)
    duration_ms = int((time.monotonic() - start) * 1000)
    exit_code = ExitCode.SUCCESS
    if any(result.exit_code != ExitCode.SUCCESS for result in results):
        exit_code = ExitCode.AGENT_FAILURE
    if errors:
        exit_code = ExitCode.RUNTIME

    return OrchestratorResult(
        case_id=case_id,
        trace_id=trace,
        duration_ms=duration_ms,
        exit_code=int(exit_code),
        agent_results=tuple(results),
        errors=_sorted_errors(errors),
    )
