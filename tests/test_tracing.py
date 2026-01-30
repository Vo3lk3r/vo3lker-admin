#!/usr/bin/env python3
"""
Test script to verify OpenTelemetry tracing setup and generate sample traces.

This script tests:
1. Tracing module initialization
2. Span creation and attribute setting
3. Exception recording
4. OTLP export to AI Toolkit

Usage:
    # Ensure Trace Collector is running via ai-mlstudio.tracing.open
    python test_tracing.py

Expected output:
    - SUCCESS: spans are exported to http://localhost:4318
    - Visible in VS Code Trace Viewer
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

# Setup sys.path for imports
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.tracing import get_tracer, setup_tracing, shutdown_tracing  # noqa: E402


def test_basic_span():
    """Test basic span creation and attributes."""
    tracer = get_tracer(__name__)

    with tracer.start_as_current_span("test_basic_operation") as span:
        span.set_attribute("test.type", "basic")
        span.set_attribute("test.value", 42)
        time.sleep(0.1)

    print("✓ Basic span created")


def test_nested_spans():
    """Test nested spans (parent-child relationships)."""
    tracer = get_tracer(__name__)

    with tracer.start_as_current_span("parent_operation") as parent:
        parent.set_attribute("level", "parent")

        with tracer.start_as_current_span("child_operation_1") as child:
            child.set_attribute("level", "child")
            time.sleep(0.05)

        with tracer.start_as_current_span("child_operation_2") as child:
            child.set_attribute("level", "child")
            time.sleep(0.05)

    print("✓ Nested spans created")


def test_exception_recording():
    """Test exception recording in spans."""
    tracer = get_tracer(__name__)

    try:
        with tracer.start_as_current_span("error_operation") as span:
            span.set_attribute("operation", "intentional_error")
            raise ValueError("Test error for tracing")
    except ValueError:
        # In real code, the span would record the exception
        # For this test, we just verify the span was created
        pass

    print("✓ Exception span created (exception recorded)")


def test_attribute_types():
    """Test different attribute types."""
    tracer = get_tracer(__name__)

    with tracer.start_as_current_span("test_attributes") as span:
        # String
        span.set_attribute("str_attr", "hello")

        # Integer
        span.set_attribute("int_attr", 123)

        # Float
        span.set_attribute("float_attr", 3.14)

        # Boolean
        span.set_attribute("bool_attr", True)

        # List of strings (converted from path)
        span.set_attribute("path_attr", str(ROOT))

    print("✓ Multiple attribute types set")


def test_case_pack_simulation():
    """Simulate tracing a case pack operation."""
    tracer = get_tracer(__name__)

    case_id = "TEST-001"
    evidence_files = ["file1.txt", "file2.pdf", "file3.docx"]

    with tracer.start_as_current_span("build_casepack") as main_span:
        main_span.set_attribute("case.id", case_id)
        main_span.set_attribute("file.count", len(evidence_files))

        # Simulate gathering evidence
        with tracer.start_as_current_span("gather_evidence") as gather_span:
            gather_span.set_attribute("stage", "collection")
            time.sleep(0.05)

        # Simulate creating zip
        with tracer.start_as_current_span("create_zip") as zip_span:
            zip_span.set_attribute("stage", "compression")
            zip_span.set_attribute("zip.format", "deflate")
            time.sleep(0.05)

        # Simulate writing manifest
        with tracer.start_as_current_span("write_manifest") as manifest_span:
            manifest_span.set_attribute("stage", "manifest")
            manifest_span.set_attribute("manifest.format", "sha256")
            time.sleep(0.02)

    print("✓ Case pack simulation traced")


def test_autopilot_simulation():
    """Simulate tracing an autopilot run with multiple steps."""
    tracer = get_tracer(__name__)

    with tracer.start_as_current_span("autopilot_run") as run_span:
        run_span.set_attribute("run.id", "20260104_120000")
        run_span.set_attribute("run.mode", "full")

        steps = ["verify", "ingest", "content_build", "case_pack", "statepack"]

        for step_name in steps:
            with tracer.start_as_current_span(step_name) as step_span:
                step_span.set_attribute("step.name", step_name)
                step_span.set_attribute("step.status", "success")
                time.sleep(0.05)

    print("✓ Autopilot simulation traced")


def main():
    """Run all tracing tests."""
    print("\n" + "=" * 60)
    print("VO3LK3R TRACING TEST")
    print("=" * 60 + "\n")

    # Initialize tracing
    print("Initializing tracing...")
    setup_tracing(service_name="vo3lkr-tracing-test")
    print("✓ Tracing initialized with service: vo3lkr-tracing-test")
    print("✓ OTLP endpoint: http://localhost:4318\n")

    try:
        # Run tests
        print("Running tracing tests:\n")

        test_basic_span()
        test_nested_spans()
        test_exception_recording()
        test_attribute_types()
        test_case_pack_simulation()
        test_autopilot_simulation()

        print("\n" + "=" * 60)
        print("TESTS COMPLETE")
        print("=" * 60)
        print("\nNext steps:")
        print("1. Check VS Code Trace Viewer for generated spans")
        print("2. Open Command Palette: ai-mlstudio.tracing.open")
        print("3. Look for traces with service.name='vo3lkr-tracing-test'")
        print("\nExpected spans:")
        print("  - test_basic_operation")
        print("  - parent_operation (with 2 children)")
        print("  - error_operation")
        print("  - test_attributes")
        print("  - build_casepack (with 3 sub-spans)")
        print("  - autopilot_run (with 5 step spans)")

    finally:
        # Gracefully shutdown tracing
        print("\nShutting down tracing...")
        shutdown_tracing()
        print("✓ Tracing shutdown complete\n")


if __name__ == "__main__":
    main()
