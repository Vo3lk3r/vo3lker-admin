from __future__ import annotations

import os
import time
from functools import wraps

import structlog
from prometheus_client import Counter, Gauge, Histogram, start_http_server

logger = structlog.get_logger("orchestrator_metrics")

_METRICS_SERVER_STARTED = False
_ORCHESTRATOR_METRICS_PORT = int(os.getenv("VO3LK3R_ORCHESTRATOR_METRICS_PORT", "8502"))

WORKFLOWS_STARTED = Counter(
    "vo3lkr_orchestrator_workflow_runs_started_total",
    "Count of orchestrator workflows that have been scheduled",
)
WORKFLOW_OUTCOME = Counter(
    "vo3lkr_orchestrator_workflow_runs_total",
    "Count of orchestrator workflow executions by outcome label",
    ["status"],
)
ACTIVE_WORKFLOWS = Gauge(
    "vo3lkr_orchestrator_active_workflows",
    "Number of orchestrator workflows currently running",
)
WORKFLOW_DURATION = Histogram(
    "vo3lkr_orchestrator_workflow_duration_seconds",
    "Duration of orchestrator workflow executions",
    buckets=[0.5, 1, 2.5, 5, 10, 30, 60, 120, 300, 600],
)


def _start_orchestrator_metrics_server(port: int | None = None) -> None:
    global _METRICS_SERVER_STARTED
    if _METRICS_SERVER_STARTED:
        return

    target_port = port or _ORCHESTRATOR_METRICS_PORT
    try:
        start_http_server(target_port)
        _METRICS_SERVER_STARTED = True
        logger.info("Started orchestrator metrics server", port=target_port)
    except OSError as exc:
        logger.warning("Failed to start orchestrator metrics server", error=str(exc), port=target_port)


def instrument_workflow(func):
    "Decorator that emits Prometheus metrics for workflow executions."

    @wraps(func)
    async def wrapper(self, *args, **kwargs):
        _start_orchestrator_metrics_server()
        WORKFLOWS_STARTED.inc()
        ACTIVE_WORKFLOWS.inc()
        start_time = time.monotonic()
        try:
            result = await func(self, *args, **kwargs)
            status_label = "success" if result.success else "failure"
            WORKFLOW_OUTCOME.labels(status=status_label).inc()
            return result
        except Exception:
            WORKFLOW_OUTCOME.labels(status="error").inc()
            raise
        finally:
            duration = time.monotonic() - start_time
            WORKFLOW_DURATION.observe(duration)
            ACTIVE_WORKFLOWS.dec()

    return wrapper
