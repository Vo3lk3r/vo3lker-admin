from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, TimeoutError
from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any, Callable
from uuid import uuid4


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


ToolHandler = Callable[[dict[str, Any]], dict[str, Any]]


@dataclass(slots=True)
class ToolExecutionRecord:
  execution_id: str
  tool_name: str
  status: str = "queued"
  input_payload: dict[str, Any] = field(default_factory=dict)
  output_payload: dict[str, Any] = field(default_factory=dict)
  error: str | None = None
  started_at: str | None = None
  finished_at: str | None = None


class ToolExecutionEngine:
  def __init__(self, max_workers: int = 4) -> None:
    self._lock = RLock()
    self._tools: dict[str, ToolHandler] = {}
    self._records: dict[str, ToolExecutionRecord] = {}
    self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="vo3lkr-tools")

  def register_tool(self, tool_name: str, handler: ToolHandler) -> None:
    if not tool_name.strip():
      raise ValueError("Tool name is required.")
    with self._lock:
      self._tools[tool_name] = handler

  def execute(self, tool_name: str, payload: dict[str, Any], timeout_seconds: int = 30) -> ToolExecutionRecord:
    if timeout_seconds <= 0:
      raise ValueError("Timeout must be greater than zero.")
    with self._lock:
      handler = self._tools.get(tool_name)
      if handler is None:
        raise KeyError(f"Unknown tool: {tool_name}")
      record = ToolExecutionRecord(
        execution_id=f"tool-exec-{uuid4()}",
        tool_name=tool_name,
        input_payload=dict(payload),
        status="running",
        started_at=_utc_now_iso(),
      )
      self._records[record.execution_id] = record

    future = self._executor.submit(handler, dict(payload))
    try:
      output = future.result(timeout=timeout_seconds)
      with self._lock:
        record.status = "completed"
        record.output_payload = dict(output or {})
        record.finished_at = _utc_now_iso()
        return record
    except TimeoutError:
      future.cancel()
      with self._lock:
        record.status = "failed"
        record.error = "Tool execution timeout."
        record.finished_at = _utc_now_iso()
        return record
    except Exception as exc:
      with self._lock:
        record.status = "failed"
        record.error = str(exc)
        record.finished_at = _utc_now_iso()
        return record

  def get_record(self, execution_id: str) -> ToolExecutionRecord:
    with self._lock:
      record = self._records.get(execution_id)
      if record is None:
        raise KeyError(f"Unknown execution id: {execution_id}")
      return record

  def shutdown(self, wait: bool = True) -> None:
    self._executor.shutdown(wait=wait)
