from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any
from uuid import uuid4


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class TraceSpan:
  trace_id: str
  span_id: str
  operation: str
  status: str = "started"
  metadata: dict[str, Any] = field(default_factory=dict)
  started_at: str = field(default_factory=_utc_now_iso)
  finished_at: str | None = None


class TraceEngine:
  def __init__(self) -> None:
    self._lock = RLock()
    self._spans: dict[str, TraceSpan] = {}

  def start_span(self, operation: str, trace_id: str | None = None, metadata: dict[str, Any] | None = None) -> TraceSpan:
    row = TraceSpan(
      trace_id=trace_id or f"trace-{uuid4()}",
      span_id=f"span-{uuid4()}",
      operation=operation.strip(),
      metadata=dict(metadata or {}),
    )
    with self._lock:
      self._spans[row.span_id] = row
      return row

  def end_span(self, span_id: str, status: str = "completed", metadata: dict[str, Any] | None = None) -> TraceSpan:
    with self._lock:
      span = self._spans.get(span_id)
      if span is None:
        raise KeyError(f"Unknown span id: {span_id}")
      span.status = status
      span.finished_at = _utc_now_iso()
      if metadata:
        span.metadata.update(metadata)
      return span

  def trace_workflows(self, trace_id: str) -> list[TraceSpan]:
    with self._lock:
      return [x for x in self._spans.values() if x.trace_id == trace_id]


def trace_workflow_steps(workflow_state: dict) -> dict:
  traces = []
  count = int(workflow_state.get("workflow_components", 0))
  for idx in range(count):
    traces.append({"trace_id": f"wf_trace_{idx+1}", "status": "captured"})
  return {"count": len(traces), "traces": traces}
