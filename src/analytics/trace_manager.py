from __future__ import annotations

import json
import os
from contextvars import ContextVar
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.config import settings
from src.logging_config import get_logger

# ContextVar for current Trace ID to link agent actions to a CoT trace
current_trace_id_var: ContextVar[str | None] = ContextVar("current_trace_id", default=None)


@dataclass
class CoTStep:
    """A single step in the Chain-of-Thought process."""

    timestamp: str
    step_type: str  # 'reasoning', 'action', 'observation', 'llm_call', 'error'
    content: Any
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class CoTTrace:
    """A full decision trace for an agent execution."""

    trace_id: str
    agent_name: str
    start_time: str
    end_time: str | None = None
    input_data: dict[str, Any] | None = None
    output_data: dict[str, Any] | None = None
    steps: list[CoTStep] = field(default_factory=list)
    status: str = "in_progress"  # "success", "failure", "in_progress"
    error: str | None = None


class TraceManager:
    """
    PHASE 22: TraceManager for persistent Chain-of-Thought (CoT) logging.
    Captures the decision-making process of agents and stores them for audit/debugging.
    """

    def __init__(self, storage_path: Path | None = None):
        self.logger = get_logger(__name__)
        self.storage_path = storage_path or (Path(settings.repo_root) / "output" / "traces")
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self._active_traces: dict[str, CoTTrace] = {}

    def start_trace(self, agent_name: str, input_data: dict[str, Any]) -> str:
        """Starts a new CoT trace for an agent."""
        import uuid

        trace_id = f"trace_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"

        trace = CoTTrace(
            trace_id=trace_id,
            agent_name=agent_name,
            start_time=datetime.now(timezone.utc).isoformat(),
            input_data=input_data,
        )

        self._active_traces[trace_id] = trace
        current_trace_id_var.set(trace_id)

        self.logger.info(f"PHASE 22: CoT Trace started for {agent_name} (ID: {trace_id})")
        return trace_id

    def add_step(
        self, step_type: str, content: Any, metadata: dict[str, Any] | None = None, trace_id: str | None = None
    ):
        """Adds a reasoning step to an active trace."""
        try:
            tid = trace_id or current_trace_id_var.get()
            self.logger.info(f"DEBUG [TraceManager]: add_step for tid={tid}, type={step_type}")
            if not tid:
                self.logger.warning(f"DEBUG [TraceManager]: No trace ID found for add_step ({step_type})")
                return

            if tid not in self._active_traces:
                self.logger.warning(
                    f"DEBUG [TraceManager]: tid={tid} not found in active traces: {list(self._active_traces.keys())}"
                )
                return

            step = CoTStep(
                timestamp=datetime.now(timezone.utc).isoformat(),
                step_type=step_type,
                content=content,
                metadata=metadata or {},
            )
            self._active_traces[tid].steps.append(step)
        except Exception as e:
            self.logger.error(f"Error in TraceManager.add_step: {e}")

    def complete_trace(
        self,
        output_data: dict[str, Any],
        status: str = "success",
        error: str | None = None,
        trace_id: str | None = None,
    ):
        """Finalizes and persists a trace."""
        try:
            tid = trace_id or current_trace_id_var.get()
            self.logger.info(f"DEBUG [TraceManager]: complete_trace for tid={tid}, status={status}")
            if not tid or tid not in self._active_traces:
                self.logger.warning(f"DEBUG [TraceManager]: tid={tid} not found in active traces for complete_trace")
                return

            trace = self._active_traces.pop(tid)
            trace.end_time = datetime.now(timezone.utc).isoformat()
            trace.output_data = output_data
            trace.status = status
            trace.error = error

            # Persist to disk
            file_path = self.storage_path / f"{tid}.json"
            try:
                with open(file_path, "w", encoding="utf-8") as f:
                    json.dump(asdict(trace), f, indent=2, default=str)
                self.logger.info(f"PHASE 22: CoT Trace completed and saved: {tid}")
            except Exception as e:
                self.logger.error(f"Failed to persist trace {tid}: {e}")
        except Exception as e:
            self.logger.error(f"Error in TraceManager.complete_trace: {e}")

    def get_recent_traces(self, limit: int = 10) -> list[dict[str, Any]]:
        """Phase 160: Retrieves recent traces from disk."""
        traces = []
        try:
            # Get all JSON files in storage path, sorted by modification time
            files = sorted(self.storage_path.glob("*.json"), key=os.path.getmtime, reverse=True)
            for f in files[:limit]:
                with open(f, encoding="utf-8") as file:
                    traces.append(json.load(file))
        except Exception as e:
            self.logger.error(f"Error loading recent traces: {e}")
        return traces

    def get_active_traces(self) -> dict[str, CoTTrace]:
        """Returns the dictionary of currently active (in-memory) traces."""
        return self._active_traces


# Global instance
trace_manager = TraceManager()
