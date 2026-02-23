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

import os
import socket
from urllib.parse import urlparse

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

_tracer_provider: TracerProvider | None = None


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name, "").lower()
    if not value:
        return default
    return value in ("1", "true", "yes", "on")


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
    if os.getenv("OTEL_TRACES_EXPORTER", "").strip().lower() == "none":
        return True
    if _env_bool("VO3LK3R_DISABLE_OTLP", False):
        return True

    host, _, _ = _parse_endpoint_host_port(endpoint)
    if host in ("localhost", "127.0.0.1", "::1"):
        return not _is_endpoint_reachable(endpoint)
    return False


def _normalize_otlp_traces_endpoint(endpoint: str) -> str:
    parsed = urlparse(endpoint)
    if parsed.scheme not in ("http", "https"):
        return endpoint
    if not parsed.path or parsed.path == "/":
        return endpoint.rstrip("/") + "/v1/traces"
    return endpoint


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

    endpoint = _normalize_otlp_traces_endpoint(otlp_endpoint)

    # Create resource with service name
    resource = Resource.create({"service.name": service_name})

    # Create tracer provider
    tracer_provider = TracerProvider(resource=resource)

    if not _should_skip_exporter(endpoint):
        otlp_exporter = OTLPSpanExporter(endpoint=endpoint)
        tracer_provider.add_span_processor(BatchSpanProcessor(otlp_exporter))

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
]
