"""
Integration guide: Adding tracing to vo3lkr automation modules.

This module shows best-practice patterns for adding OpenTelemetry tracing
to the existing automation.py, case_pack.py, and other task modules.

Patterns demonstrated:
1. Module-level tracer initialization
2. Span creation with context
3. Attribute setting for observability
4. Error/exception tracking
5. Metric annotations
"""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager

from src.tracing import get_tracer

# Module-level tracer (lazy-initialized on first use)
_module_tracer = get_tracer(__name__)


@contextmanager
def trace_operation(
    operation_name: str,
    attributes: dict[str, str | int | float | bool] | None = None,
) -> Generator[None, None, None]:
    """
    Context manager for tracing an operation with attributes.

    Usage in existing code:
        def run_automation(...):
            with trace_operation("run_automation", {"input_path": str(input_path)}):
                # existing logic here
                pass

    Args:
        operation_name: Name of the operation (becomes span name)
        attributes: Optional dict of span attributes

    Yields:
        None (use via context manager)
    """
    with _module_tracer.start_as_current_span(operation_name) as span:
        if attributes:
            for key, value in attributes.items():
                try:
                    span.set_attribute(key, value)
                except Exception:
                    # Skip attributes that can't be set (types not supported)
                    pass
        yield


# ============================================================================
# EXAMPLE INTEGRATIONS (copy patterns to actual modules)
# ============================================================================


def example_automation_integration():
    """
    Example: How to add tracing to automation.py

    In automation.py, add this pattern to run_automation():

    ```python
    def run_automation(...):
        from src.tracing import trace_operation

        with trace_operation(
            "run_automation",
            {
                "input_path": str(input_path),
                "output_dir": str(out_dir),
                "zip_enabled": zip_enabled,
            },
        ):
            # existing code continues
            try:
                files = list(_iter_txt_files(input_path))
                with _module_tracer.start_as_current_span("process_files") as span:
                    span.set_attribute("file.count", len(files))
                    # process files...
            except Exception as e:
                span.record_exception(e)
                raise
    ```
    """
    pass


def example_case_pack_integration():
    """
    Example: How to add tracing to case_pack.py

    In case_pack.py main functions, add patterns like:

    ```python
    def build_casepack(...):
        with trace_operation(
            "build_casepack",
            {"case_id": case_id, "evidence_count": len(evidence_files)},
        ):
            try:
                # Existing zip creation logic
                with _module_tracer.start_as_current_span("create_zip") as span:
                    span.set_attribute("zip.path", str(zip_path))
                    # zip creation...

                # Manifest generation
                with _module_tracer.start_as_current_span("write_manifest") as span:
                    span.set_attribute("manifest.format", "sha256")
                    # manifest write...

            except Exception as e:
                # Span automatically records exception when exited
                raise
    ```
    """
    pass


def example_content_build_integration():
    """
    Example: How to add tracing to content_build.py

    ```python
    def build_content(...):
        from src.tracing import get_tracer

        tracer = get_tracer(__name__)
        with tracer.start_as_current_span("build_content") as span:
            span.set_attribute("content.source", str(source))

            # Process queue
            with tracer.start_as_current_span("process_queue") as proc_span:
                for item in content_queue:
                    with tracer.start_as_current_span("process_item") as item_span:
                        item_span.set_attribute("item.id", item.id)
                        # process...
    ```
    """
    pass


# ============================================================================
# SETUP FOR TASK MODULES (add to entry points)
# ============================================================================


def example_autopilot_setup():
    """
    Example: How to initialize tracing in autopilot entry point

    In the main autopilot function (vo3lkr.ps1 Invoke-AutopilotStatepack):

    ```powershell
    # After venv setup, before running Python tasks:
    & $venvPython -c @"
    import sys
    from src.tracing import setup_tracing
    setup_tracing(service_name='vo3lkr-autopilot')
    "@
    ```

    Or add to Python entry points directly:

    ```python
    if __name__ == "__main__":
        from src.tracing import setup_tracing, shutdown_tracing

        try:
            setup_tracing(service_name="vo3lkr-ingest")
            # ... run main logic ...
        finally:
            shutdown_tracing()
    ```
    """
    pass


# ============================================================================
# ENVIRONMENT VARIABLE CONFIGURATION
# ============================================================================

"""
Users can customize tracing via environment variables:

OTEL_EXPORTER_OTLP_ENDPOINT
  - Override default AI Toolkit endpoint
  - Default: http://localhost:4318
  - Example: OTEL_EXPORTER_OTLP_ENDPOINT=http://jaeger:4318

OTEL_EXPORTER_OTLP_HEADERS
  - Add custom headers (auth, etc.)
  - Example: OTEL_EXPORTER_OTLP_HEADERS="Authorization=Bearer token123"

OTEL_EXPORTER_OTLP_TIMEOUT
  - Timeout in milliseconds (default: 10000)
  - Example: OTEL_EXPORTER_OTLP_TIMEOUT=5000

OTEL_TRACES_SAMPLER
  - Sampling strategy (default: always_on)
  - Options: always_on, always_off, traceidratio
  - Example: OTEL_TRACES_SAMPLER=traceidratio
  - Example: OTEL_TRACES_SAMPLER_ARG=0.1  (10% sampling)
"""


__all__ = [
    "trace_operation",
    "get_tracer",
    "example_automation_integration",
    "example_case_pack_integration",
    "example_content_build_integration",
    "example_autopilot_setup",
]
