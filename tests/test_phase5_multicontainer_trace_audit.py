"""Tests for phase5 multi-container trace audit."""

from __future__ import annotations

from tools.phase5_multicontainer_trace_audit import run_multicontainer_trace_audit


def test_multicontainer_trace_audit_passes_for_default_service_chain():
    report = run_multicontainer_trace_audit(
        [
            "orchestrator",
            "agent_compliance",
            "agent_content_build",
            "report_aggregator",
        ]
    )

    assert report["status"] == "pass"
    checks = report["checks"]
    assert checks["all_boundaries_have_traceparent"] is True
    assert checks["single_trace_id_across_all_services"] is True
    assert checks["parent_chain_contiguous"] is True
    assert len(report["services"]) == 4

