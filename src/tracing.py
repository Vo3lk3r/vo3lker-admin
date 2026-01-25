"""
OpenTelemetry tracing setup for vo3lkr automation orchestrator.

This module initializes tracing for all Python task modules (automation, case_pack, etc.)
using the AI Toolkit's OTLP endpoint (http://localhost:4318).

Usage:
    from src.tracing import setup_tracing, get_tracer

    setup_tracing(service_name="vo3lkr")
    tracer = get_tracer(__name__)
"""

from __future__ import annotations

import json
import socket
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlparse

from opentelemetry import propagate, trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, SpanExporter, SpanExportResult

_tracer_provider: TracerProvider | None = None


def inject_context(carrier: dict[str, str]) -> None:
    """
    Inject current trace context into a carrier (e.g., HTTP headers).
    Used for distributed tracing.
    """
    propagate.inject(carrier)


def extract_context(carrier: dict[str, str]) -> trace.Context:
    """
    Extract trace context from a carrier (e.g., HTTP headers).
    Used for distributed tracing.
    """
    return propagate.extract(carrier)


def get_correlation_id() -> str | None:
    """
    Get the current trace ID as a correlation ID string.
    """
    span = trace.get_current_span()
    if span and span.get_span_context().is_valid:
        return f"{span.get_span_context().trace_id:032x}"
    return None


@contextmanager
def trace_operation(
    name: str,
    attributes: dict[str, str | int | float | bool] | None = None,
    context: trace.Context | None = None,
) -> Iterator[trace.Span]:
    """
    Context manager for tracing an operation.

    Args:
        name: Name of the operation/span
        attributes: Optional dictionary of attributes to add to the span
        context: Optional context for distributed tracing

    Yields:
        The created Span object
    """
    tracer = get_tracer("vo3lkr.tracing")
    with tracer.start_as_current_span(name, context=context) as span:
        if attributes:
            for key, value in attributes.items():
                span.set_attribute(key, value)
        yield span


def record_span_tokens(span: trace.Span, prompt: int = 0, completion: int = 0, total: int = 0) -> None:
    """Record token metrics as attributes on a span."""
    if not span or not span.is_recording():
        return

    if prompt > 0:
        span.set_attribute("llm.usage.prompt_tokens", prompt)
    if completion > 0:
        span.set_attribute("llm.usage.completion_tokens", completion)
    if total > 0:
        span.set_attribute("llm.usage.total_tokens", total)
    elif prompt > 0 or completion > 0:
        span.set_attribute("llm.usage.total_tokens", prompt + completion)


class JsonFileSpanExporter(SpanExporter):
    def __init__(self, file_path: Path):
        self.file_path = file_path
        self.file_path.parent.mkdir(parents=True, exist_ok=True)

    def export(self, spans):
        try:
            with open(self.file_path, "a", encoding="utf-8") as f:
                for span in spans:
                    span_dict = {
                        "name": span.name,
                        "trace_id": f"{span.context.trace_id:032x}",
                        "span_id": f"{span.context.span_id:016x}",
                        "start_time": span.start_time,
                        "end_time": span.end_time,
                        "duration_ms": round((span.end_time - span.start_time) / 1e6, 2)
                        if span.end_time and span.start_time
                        else 0,
                        "status": str(span.status.status_code).replace("StatusCode.", ""),
                        "attributes": dict(span.attributes) if span.attributes else {},
                    }
                    f.write(json.dumps(span_dict) + "\n")
            return SpanExportResult.SUCCESS
        except Exception:
            return SpanExportResult.FAILURE

    def shutdown(self):
        pass


def _parse_endpoint_host_port(endpoint: str) -> tuple[str | None, int | None, str | None]:
    parsed = urlparse(endpoint)
    return parsed.hostname, parsed.port, parsed.scheme


def _is_endpoint_reachable(endpoint: str, timeout: float = 0.2) -> bool:
    host, port, scheme = _parse_endpoint_host_port(endpoint)
    if not host:
        return True
    if port is None:
        port = 443 if scheme == "https" else 80
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _should_skip_exporter(endpoint: str) -> bool:
    # All checks use centralized config in src/config.py
    # For now, always attempt connection (config will control via service_name filters)
    host, _, _ = _parse_endpoint_host_port(endpoint)
    if host in ("localhost", "127.0.0.1", "::1"):
        # Try to reach localhost endpoints
        return not _is_endpoint_reachable(endpoint)
    return False


def setup_tracing(
    service_name: str = "vo3lkr",
    otlp_endpoint: str | None = None,
) -> TracerProvider:
    """
    Initialize OpenTelemetry tracing with OTLP exporter.

    Args:
        service_name: Service name for resource identification (default: "vo3lkr")
        otlp_endpoint: OTLP HTTP endpoint (default: from src.config.get_settings().otlp_endpoint)

    Returns:
        Configured TracerProvider instance

    Example:
        >>> setup_tracing(service_name="vo3lkr-verify")
        >>> tracer = get_tracer("src.automation")
    """
    global _tracer_provider

    # Use provided endpoint or load from config
    if otlp_endpoint is None:
        try:
            from src.config import get_settings

            otlp_endpoint = get_settings().otlp_endpoint
        except Exception:
            otlp_endpoint = "http://localhost:4318"

    endpoint = otlp_endpoint

    # Create resource with service name
    resource = Resource.create({"service.name": service_name})

    # Create tracer provider
    tracer_provider = TracerProvider(resource=resource)

    if not _should_skip_exporter(endpoint):
        otlp_exporter = OTLPSpanExporter(endpoint=endpoint)
        tracer_provider.add_span_processor(BatchSpanProcessor(otlp_exporter))

    # Add File Exporter for Dashboard
    try:
        from src.config import get_settings

        log_dir = get_settings().repo_root / "logs"
        file_exporter = JsonFileSpanExporter(log_dir / "traces.jsonl")
        tracer_provider.add_span_processor(BatchSpanProcessor(file_exporter))
    except Exception as e:
        print(f"Failed to setup file exporter: {e}")

    # Set as global tracer provider
    trace.set_tracer_provider(tracer_provider)
    _tracer_provider = tracer_provider

    return tracer_provider


def get_tracer(name: str, version: str = "1.0.0") -> trace.Tracer:
    """
    Get a tracer instance for the given module name.

    Args:
        name: Module name (typically __name__)
        version: Version of the module (default: "1.0.0")

    Returns:
        Configured Tracer instance

    Example:
        >>> tracer = get_tracer(__name__)
        >>> with tracer.start_as_current_span("process_file") as span:
        ...     span.set_attribute("file.name", "test.txt")
    """
    if _tracer_provider is None:
        # Initialize with defaults if not yet setup
        setup_tracing()

    tracer_provider = trace.get_tracer_provider()
    # Note: version parameter is optional and not all implementations support it
    try:
        return tracer_provider.get_tracer(name, version=version)
    except TypeError:
        # Fallback if version is not supported
        return tracer_provider.get_tracer(name)


def shutdown_tracing() -> None:
    """
    Gracefully shutdown tracer provider and export pending spans.

    Should be called at the end of the application.
    """
    global _tracer_provider
    if _tracer_provider is not None:
        _tracer_provider.force_flush()
        _tracer_provider.shutdown()
        _tracer_provider = None


__all__ = [
    "setup_tracing",
    "get_tracer",
    "shutdown_tracing",
    "trace_operation",
    "inject_context",
    "extract_context",
]
