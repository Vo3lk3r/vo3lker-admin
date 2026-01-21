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

import functools
import os
import socket
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any, TypeVar
from urllib.parse import urlparse

from opentelemetry import metrics, trace
from opentelemetry.context import attach
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.propagate import extract
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

_tracer_provider: TracerProvider | None = None
_meter_provider: MeterProvider | None = None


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
    global _tracer_provider, _meter_provider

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

    # Create meter provider
    readers = []
    if not _should_skip_exporter(endpoint):
        reader = PeriodicExportingMetricReader(OTLPMetricExporter(endpoint=endpoint))
        readers.append(reader)

    meter_provider = MeterProvider(resource=resource, metric_readers=readers)

    # Auto-extract W3C Trace Context from environment (for distributed tracing)
    traceparent = os.environ.get("TRACEPARENT")
    if traceparent:
        try:
            # Create a carrier dict that opentelemetry can understand
            carrier = {"traceparent": traceparent}
            ctx = extract(carrier)
            attach(ctx)
            # We don't log here to avoid circular dependency or noise, but it's active
        except Exception:
            pass  # Fail silently on invalid context to ensure robustness

    if not _should_skip_exporter(endpoint):
        otlp_exporter = OTLPSpanExporter(endpoint=endpoint)
        tracer_provider.add_span_processor(BatchSpanProcessor(otlp_exporter))

    # Set as global providers
    trace.set_tracer_provider(tracer_provider)
    metrics.set_meter_provider(meter_provider)

    _tracer_provider = tracer_provider
    _meter_provider = meter_provider

    # Attempt to propagate context from environment (TRACEPARENT)
    # This enables distributed tracing across process boundaries (e.g. from PowerShell Start-Job)
    try:
        context = extract(os.environ)
        if context:
            attach(context)
    except Exception:
        pass  # Fail safe if propagation context is invalid

    return tracer_provider


def get_meter(name: str, version: str = "1.0.0") -> metrics.Meter:
    """
    Get a meter instance for the given module name.

    Args:
        name: Module name
        version: Version of the module

    Returns:
        Configured Meter instance
    """
    if _meter_provider is None:
        setup_tracing()

    meter_provider = metrics.get_meter_provider()
    return meter_provider.get_meter(name, version=version)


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
    Gracefully shutdown tracer/meter providers and export pending data.

    Should be called at the end of the application.
    """
    global _tracer_provider, _meter_provider
    if _tracer_provider is not None:
        _tracer_provider.force_flush()
        _tracer_provider.shutdown()
        _tracer_provider = None

    if _meter_provider is not None:
        _meter_provider.force_flush()
        _meter_provider.shutdown()
        _meter_provider = None


@contextmanager
def trace_operation(name: str, attributes: dict[str, Any] | None = None) -> Iterator[trace.Span]:
    """
    Context manager for tracing an operation.

    Args:
        name: Name of the operation
        attributes: Optional attributes to add to the span

    Yields:
        The created span
    """
    tracer = get_tracer("vo3lkr.operation")
    with tracer.start_as_current_span(name) as span:
        if attributes:
            for key, value in attributes.items():
                span.set_attribute(key, value)
        yield span


R = TypeVar("R")


def trace_agent_task(name: str | None = None) -> Callable[[Callable[..., R]], Callable[..., R]]:
    """
    Decorator to trace an agent task.

    Args:
        name: Optional custom name for the span. If None, uses function name.

    Example:
        @trace_agent_task()
        def my_task(param):
            ...
    """

    def decorator(func: Callable[..., R]) -> Callable[..., R]:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> R:
            tracer = get_tracer(func.__module__)
            span_name = name or func.__name__
            with tracer.start_as_current_span(span_name) as span:
                span.set_attribute("task.function", func.__name__)
                span.set_attribute("task.module", func.__module__)
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    span.record_exception(e)
                    span.set_status(trace.Status(trace.StatusCode.ERROR))
                    raise

        return wrapper

    return decorator


_gen_ai_token_counter = None


def record_gen_ai_usage(
    span: trace.Span | None = None,
    model: str = "unknown",
    input_tokens: int = 0,
    output_tokens: int = 0,
) -> None:
    """
    Record Generative AI token usage metrics as span attributes AND metrics.

    Args:
        span: The span to record attributes on (default: current span)
        model: Model name (e.g., "gpt-4o", "claude-3-5-sonnet")
        input_tokens: Number of prompt tokens
        output_tokens: Number of completion tokens
    """
    global _gen_ai_token_counter

    # 1. Record Span Attributes
    if span is None:
        span = trace.get_current_span()

    if not hasattr(span, "set_attribute") or not hasattr(span, "is_recording"):
        return

    if span.is_recording():
        span.set_attribute("gen_ai.system", "azure_openai")
        span.set_attribute("gen_ai.request.model", model)
        span.set_attribute("gen_ai.usage.input_tokens", input_tokens)
        span.set_attribute("gen_ai.usage.output_tokens", output_tokens)

    # 2. Record Metric
    try:
        if _gen_ai_token_counter is None:
            meter = get_meter("vo3lkr.ai")
            _gen_ai_token_counter = meter.create_counter(
                "gen_ai.token.usage", description="Token usage for Generative AI models", unit="tokens"
            )

        if input_tokens > 0:
            _gen_ai_token_counter.add(input_tokens, {"model": model, "type": "input"})

        if output_tokens > 0:
            _gen_ai_token_counter.add(output_tokens, {"model": model, "type": "output"})
    except Exception:
        # Don't fail the application if metrics fail
        pass


__all__ = [
    "setup_tracing",
    "get_tracer",
    "get_meter",
    "shutdown_tracing",
    "trace_operation",
    "trace_agent_task",
    "record_gen_ai_usage",
]
