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
from typing import Optional

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

_tracer_provider: Optional[TracerProvider] = None


def _parse_endpoint_host_port(endpoint: str) -> tuple[Optional[str], Optional[int], Optional[str]]:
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

    disable = os.getenv("VO3LK3R_DISABLE_OTLP", "").strip().lower()
    if disable in ("1", "true", "yes"):
        return True

    host, _, _ = _parse_endpoint_host_port(endpoint)
    auto_skip = os.getenv("VO3LK3R_TRACE_SKIP_OFFLINE", "1").strip().lower() in ("1", "true", "yes")
    if auto_skip and host in ("localhost", "127.0.0.1", "::1"):
        return not _is_endpoint_reachable(endpoint)

    return False


def setup_tracing(
    service_name: str = "vo3lkr",
    otlp_endpoint: str = "http://localhost:4318",
) -> TracerProvider:
    """
    Initialize OpenTelemetry tracing with OTLP exporter.

    Args:
        service_name: Service name for resource identification (default: "vo3lkr")
        otlp_endpoint: OTLP HTTP endpoint (default: AI Toolkit's endpoint)

    Returns:
        Configured TracerProvider instance

    Example:
        >>> setup_tracing(service_name="vo3lkr-verify")
        >>> tracer = get_tracer("src.automation")
    """
    global _tracer_provider

    # Allow environment override for endpoint
    endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", otlp_endpoint)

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
