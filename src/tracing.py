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
import os
import socket
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

try:
    from opentelemetry import propagate, trace
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter as HTTPSpanExporter

    try:
        from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter as GRPCSpanExporter

        _grpc_available = True
    except ImportError:
        _grpc_available = False
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor, SpanExporter, SpanExportResult

    # PHASE 146: Auto-Instrumentation for Redis and Asyncio
    try:
        from opentelemetry.instrumentation.redis import RedisInstrumentor

        _redis_instrumentor = RedisInstrumentor()
        _redis_available = True
    except ImportError:
        _redis_available = False

    try:
        from opentelemetry.instrumentation.asyncio import AsyncioInstrumentor

        _asyncio_instrumentor = AsyncioInstrumentor()
        _asyncio_available = True
    except ImportError:
        _asyncio_available = False

    _otel_available = True
except ImportError:
    _otel_available = False
    _redis_available = False
    _asyncio_available = False

_tracer_provider: TracerProvider | None = None


def _truthy_env(name: str, default: str = "0") -> bool:
    value = os.getenv(name, default)
    return value.strip().lower() in {"1", "true", "yes", "on"}


def inject_context(carrier: dict[str, str]) -> None:
    """
    Inject current trace context into a carrier (e.g., HTTP headers).
    Used for distributed tracing.
    """
    if _otel_available:
        propagate.inject(carrier)


def extract_context(carrier: dict[str, str]) -> Any:
    """
    Extract trace context from a carrier (e.g., HTTP headers).
    Used for distributed tracing.
    """
    if _otel_available:
        return propagate.extract(carrier)
    return None


def get_correlation_id() -> str | None:
    """
    Get the current trace ID as a correlation ID string.
    """
    if not _otel_available:
        return None
    span = trace.get_current_span()
    if span and span.get_span_context().is_valid:
        return f"{span.get_span_context().trace_id:032x}"
    return None


@contextmanager
def trace_operation(
    name: str,
    attributes: dict[str, str | int | float | bool] | None = None,
    context: Any | None = None,
) -> Iterator[Any]:
    """
    Context manager for tracing an operation.
    """
    tracer = get_tracer("vo3lkr.tracing")
    with tracer.start_as_current_span(name, context=context) as span:
        if attributes:
            for key, value in attributes.items():
                span.set_attribute(key, value)
        yield span


def record_span_tokens(span: Any, prompt: int = 0, completion: int = 0, total: int = 0) -> None:
    """Record token metrics as attributes on a span."""
    if not _otel_available or not span or not span.is_recording():
        return

    if prompt > 0:
        span.set_attribute("llm.usage.prompt_tokens", prompt)
    if completion > 0:
        span.set_attribute("llm.usage.completion_tokens", completion)
    if total > 0:
        span.set_attribute("llm.usage.total_tokens", total)
    elif prompt > 0 or completion > 0:
        span.set_attribute("llm.usage.total_tokens", prompt + completion)


if _otel_available:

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
else:

    class JsonFileSpanExporter:
        def __init__(self, *args, **kwargs):
            pass

        def export(self, *args, **kwargs):
            pass

        def shutdown(self, *args, **kwargs):
            pass


def _parse_endpoint_host_port(endpoint: str) -> tuple[str | None, int | None, str | None]:
    parsed = urlparse(endpoint)
    return parsed.hostname, parsed.port, parsed.scheme


def _normalize_http_trace_endpoint(endpoint: str) -> str:
    """
    Ensure OTLP HTTP trace endpoint includes /v1/traces.

    Some setups expose OTLP on a base URL (e.g. http://localhost:4318).
    The HTTP exporter expects the trace route /v1/traces.
    """
    parsed = urlparse(endpoint)
    if parsed.scheme not in {"http", "https"}:
        return endpoint

    path = parsed.path or ""
    if path.endswith("/v1/traces"):
        return endpoint
    if path in {"", "/"}:
        return endpoint.rstrip("/") + "/v1/traces"
    if path.endswith("/v1"):
        return endpoint.rstrip("/") + "/traces"
    return endpoint.rstrip("/") + "/v1/traces"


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
    if os.getenv("OTEL_TRACES_EXPORTER", "").strip().lower() == "none":
        return True
    if _truthy_env("VO3LK3R_DISABLE_OTLP", "0"):
        return True

    skip_offline = _truthy_env("VO3LK3R_TRACE_SKIP_OFFLINE", "1")
    if not skip_offline:
        return False

    host, _, _ = _parse_endpoint_host_port(endpoint)
    if host in ("localhost", "127.0.0.1", "::1"):
        # Try to reach localhost endpoints
        return not _is_endpoint_reachable(endpoint)
    return False


class MockSpan:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def set_attribute(self, *args, **kwargs):
        pass

    def set_status(self, *args, **kwargs):
        pass

    def record_exception(self, *args, **kwargs):
        pass

    def is_recording(self):
        return False


class MockTracer:
    @contextmanager
    def start_as_current_span(self, *args, **kwargs):
        yield MockSpan()


def setup_tracing(
    service_name: str = "vo3lkr",
    otlp_endpoint: str | None = None,
    json_path: Path | None = None,
) -> TracerProvider | None:
    """
    Setup tracing with OTLP and/or JSON file exporters.
    """
    if not _otel_available:
        return None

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
        import os

        protocol = os.getenv("OTEL_EXPORTER_OTLP_PROTOCOL", "http/protobuf")

        if (protocol == "grpc" or ":4317" in endpoint) and _grpc_available:
            otlp_exporter = GRPCSpanExporter(endpoint=endpoint)
            print(f"TRACING: Using gRPC Exporter for endpoint {endpoint}")
        else:
            # Fallback to HTTP
            http_endpoint = _normalize_http_trace_endpoint(endpoint)
            otlp_exporter = HTTPSpanExporter(endpoint=http_endpoint)
            print(f"TRACING: Using HTTP Exporter for endpoint {http_endpoint}")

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

    # PHASE 146: Enable Auto-Instrumentation
    if _redis_available:
        try:
            _redis_instrumentor.instrument(tracer_provider=tracer_provider)
        except Exception as e:
            print(f"Redis instrumentation failed: {e}")

    if _asyncio_available and not _truthy_env("VO3LK3R_TEST_MODE", "0"):
        try:
            _asyncio_instrumentor.instrument(tracer_provider=tracer_provider)
        except Exception as e:
            print(f"Asyncio instrumentation failed: {e}")

    return tracer_provider


def get_tracer(name: str, version: str = "1.0.0") -> Any:
    """
    Get an OpenTelemetry tracer.
    """
    if not _otel_available:
        return MockTracer()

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
        try:
            _tracer_provider.force_flush(timeout_millis=1000)
        except TypeError:
            _tracer_provider.force_flush()
        except Exception:
            pass
        try:
            _tracer_provider.shutdown(timeout_millis=1000)
        except TypeError:
            _tracer_provider.shutdown()
        except Exception:
            pass
        _tracer_provider = None


__all__ = [
    "setup_tracing",
    "get_tracer",
    "shutdown_tracing",
    "trace_operation",
    "inject_context",
    "extract_context",
]
