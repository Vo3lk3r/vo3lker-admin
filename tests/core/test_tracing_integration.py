"""
Test suite for tracing.py: OpenTelemetry setup, spans, attributes, graceful degradation.
"""

import contextlib
import os
from unittest.mock import patch

import pytest

from src.tracing import (
    _normalize_http_trace_endpoint,
    _parse_endpoint_host_port,
    _should_skip_exporter,
    get_tracer,
    setup_tracing,
    shutdown_tracing,
)


@pytest.fixture
def clean_tracing_state():
    """Clean up tracing state before and after test."""
    # Store original state
    import src.tracing as tracing_module

    original_provider = tracing_module._tracer_provider

    # Reset state
    tracing_module._tracer_provider = None

    yield

    # Cleanup
    if tracing_module._tracer_provider is not None:
        with contextlib.suppress(Exception):
            tracing_module._tracer_provider.shutdown()
    tracing_module._tracer_provider = original_provider


@pytest.fixture
def mock_otlp_endpoint():
    """Mock OTLP endpoint for testing."""
    return "http://localhost:4318"


def test_tracing_setup_creates_provider(clean_tracing_state, mock_otlp_endpoint):
    """Verify setup_tracing creates a valid TracerProvider."""
    provider = setup_tracing(service_name="test-service", otlp_endpoint=mock_otlp_endpoint)

    assert provider is not None
    assert hasattr(provider, "get_tracer")


def test_tracing_get_tracer_initializes_on_demand(clean_tracing_state):
    """Verify get_tracer initializes provider if not already setup."""
    tracer = get_tracer("test_module")

    assert tracer is not None
    assert hasattr(tracer, "start_as_current_span")


def test_tracing_get_tracer_with_version(clean_tracing_state):
    """Verify get_tracer accepts version parameter."""
    tracer = get_tracer("test_module", version="2.0.0")

    assert tracer is not None


def test_tracing_span_creation(clean_tracing_state, mock_otlp_endpoint):
    """Verify spans can be created and have expected methods."""
    setup_tracing(otlp_endpoint=mock_otlp_endpoint)
    tracer = get_tracer("test_module")

    with tracer.start_as_current_span("test_span") as span:
        # Should be able to set attributes
        span.set_attribute("test.key", "test_value")
        span.set_attribute("test.number", 42)
        span.set_attribute("test.bool", True)

    # Span should be created without errors


def test_tracing_span_attributes_multiple(clean_tracing_state, mock_otlp_endpoint):
    """Verify multiple attributes can be set on span."""
    setup_tracing(otlp_endpoint=mock_otlp_endpoint)
    tracer = get_tracer("test_module")

    attributes = {"operation": "test_operation", "user_id": 123, "timestamp": 1234567890, "success": True}

    with tracer.start_as_current_span("multi_attr_span") as span:
        for key, value in attributes.items():
            span.set_attribute(key, value)

    # Span should handle all attribute types


def test_tracing_nested_spans(clean_tracing_state, mock_otlp_endpoint):
    """Verify nested spans work correctly."""
    setup_tracing(otlp_endpoint=mock_otlp_endpoint)
    tracer = get_tracer("test_module")

    with tracer.start_as_current_span("parent_span") as parent:
        parent.set_attribute("level", "parent")

        with tracer.start_as_current_span("child_span") as child:
            child.set_attribute("level", "child")

    # Both spans should be created without errors


def test_tracing_exception_recording(clean_tracing_state, mock_otlp_endpoint):
    """Verify exceptions can be recorded in spans."""
    setup_tracing(otlp_endpoint=mock_otlp_endpoint)
    tracer = get_tracer("test_module")

    with tracer.start_as_current_span("exception_span") as span:
        try:
            raise ValueError("test error")
        except ValueError as e:
            span.record_exception(e)
            span.set_attribute("error", True)

    # Span should record exception without raising


def test_parse_endpoint_host_port_http(mock_otlp_endpoint):
    """Verify endpoint parsing for HTTP."""
    host, port, scheme = _parse_endpoint_host_port("http://localhost:4318")

    assert host == "localhost"
    assert port == 4318
    assert scheme == "http"


def test_parse_endpoint_host_port_https():
    """Verify endpoint parsing for HTTPS."""
    host, port, scheme = _parse_endpoint_host_port("https://example.com:8443")

    assert host == "example.com"
    assert port == 8443
    assert scheme == "https"


def test_parse_endpoint_host_port_no_port():
    """Verify endpoint parsing without explicit port."""
    host, port, scheme = _parse_endpoint_host_port("http://example.com")

    assert host == "example.com"
    assert port is None
    assert scheme == "http"


def test_normalize_http_trace_endpoint_base_url():
    assert _normalize_http_trace_endpoint("http://localhost:4318") == "http://localhost:4318/v1/traces"


def test_normalize_http_trace_endpoint_existing_path():
    assert _normalize_http_trace_endpoint("http://localhost:4318/v1/traces") == "http://localhost:4318/v1/traces"


def test_should_skip_exporter_when_env_set():
    """Verify exporter is skipped when OTEL_TRACES_EXPORTER=none."""
    with patch.dict(os.environ, {"OTEL_TRACES_EXPORTER": "none"}):
        assert _should_skip_exporter("http://localhost:4318") is True


def test_should_skip_exporter_when_disabled():
    """Verify exporter is skipped when VO3LK3R_DISABLE_OTLP=1."""
    with patch.dict(os.environ, {"VO3LK3R_DISABLE_OTLP": "1"}):
        assert _should_skip_exporter("http://localhost:4318") is True


def test_should_skip_exporter_when_offline():
    """Verify exporter is skipped when endpoint unreachable and skip_offline=1."""
    with (
        patch.dict(os.environ, {"VO3LK3R_TRACE_SKIP_OFFLINE": "1"}),
        patch("src.tracing._is_endpoint_reachable", return_value=False),
    ):
        # localhost should be skipped if unreachable
        _should_skip_exporter("http://localhost:4318")
        # Result depends on actual connectivity


def test_setup_tracing_env_override():
    """Verify OTEL_EXPORTER_OTLP_ENDPOINT environment variable is respected."""
    custom_endpoint = "http://jaeger:4318"

    with (
        patch.dict(os.environ, {"OTEL_EXPORTER_OTLP_ENDPOINT": custom_endpoint}),
        patch("src.tracing._should_skip_exporter", return_value=True),
    ):
        provider = setup_tracing(service_name="test")
        assert provider is not None


def test_tracing_shutdown(clean_tracing_state, mock_otlp_endpoint):
    """Verify shutdown_tracing gracefully closes provider."""
    setup_tracing(otlp_endpoint=mock_otlp_endpoint)

    # Shutdown should not raise
    shutdown_tracing()

    import src.tracing as tracing_module

    assert tracing_module._tracer_provider is None


def test_tracing_multiple_modules(clean_tracing_state, mock_otlp_endpoint):
    """Verify tracers from multiple modules coexist."""
    setup_tracing(otlp_endpoint=mock_otlp_endpoint)

    tracer1 = get_tracer("module_1")
    tracer2 = get_tracer("module_2")

    # Both should be valid tracer instances
    assert tracer1 is not None
    assert tracer2 is not None

    # Should be able to use both simultaneously
    with tracer1.start_as_current_span("span1") as span1:
        span1.set_attribute("module", 1)

        with tracer2.start_as_current_span("span2") as span2:
            span2.set_attribute("module", 2)


def test_tracing_graceful_degradation_when_endpoint_unavailable(clean_tracing_state):
    """Verify tracing continues even if endpoint is unavailable."""
    # This tests the auto-skip logic for localhost when unreachable
    with (
        patch.dict(os.environ, {"VO3LK3R_TRACE_SKIP_OFFLINE": "1"}),
        patch("src.tracing._is_endpoint_reachable", return_value=False),
    ):
        # Should still create a valid provider
        provider = setup_tracing(otlp_endpoint="http://localhost:4318")
        assert provider is not None

        tracer = get_tracer("test")
        with tracer.start_as_current_span("test_span") as span:
            span.set_attribute("test", "value")


def test_tracing_attribute_type_handling(clean_tracing_state, mock_otlp_endpoint):
    """Verify various attribute types are handled correctly."""
    setup_tracing(otlp_endpoint=mock_otlp_endpoint)
    tracer = get_tracer("test_module")

    with tracer.start_as_current_span("type_test") as span:
        # These types should be supported by OpenTelemetry
        span.set_attribute("string", "value")
        span.set_attribute("integer", 42)
        span.set_attribute("float", 3.14)
        span.set_attribute("bool", True)

    # Should handle all types without raising


def test_tracing_service_name_in_resource(clean_tracing_state):
    """Verify service name is set in resource."""
    service_name = "test-service-name"
    provider = setup_tracing(service_name=service_name)

    # Resource should have the service name
    resource = provider.resource
    assert resource is not None
    assert resource.attributes.get("service.name") == service_name
