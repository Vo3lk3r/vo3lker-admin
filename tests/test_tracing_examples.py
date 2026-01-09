from __future__ import annotations

from src.tracing_integration_examples import (
    example_automation_integration,
    example_autopilot_setup,
    example_case_pack_integration,
    example_content_build_integration,
    trace_operation,
)


def test_trace_operation_runs_with_attributes():
    with trace_operation("sample_op", {"flag": True, "count": 2}):
        # No-op body to ensure context manager executes
        pass


def test_example_helpers_are_callable():
    # The example helpers are illustrative; calling them should be safe no-ops
    example_automation_integration()
    example_case_pack_integration()
    example_content_build_integration()
    example_autopilot_setup()


def test_trace_operation_handles_attribute_errors(monkeypatch):
    class StubSpan:
        def set_attribute(self, *_, **__):
            raise ValueError("bad attr")

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    class StubTracer:
        def start_as_current_span(self, *_args, **_kwargs):
            return StubSpan()

    # Patch tracer so setting attributes triggers the guarded exception path
    monkeypatch.setattr("src.tracing_integration_examples._module_tracer", StubTracer())

    with trace_operation("attr_error", {"x": object()}):
        pass
