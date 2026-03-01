#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from opentelemetry.context import attach, detach
from opentelemetry.propagate import extract, inject

# Ensure repo root is importable when running from tools/.
REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.tracing import get_tracer, setup_tracing, shutdown_tracing


DEFAULT_SERVICES = [
    "orchestrator",
    "agent_compliance",
    "agent_content_build",
    "report_aggregator",
]


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _trace_hex(span_ctx: Any) -> str:
    return f"{span_ctx.trace_id:032x}"


def _span_hex(span_ctx: Any) -> str:
    return f"{span_ctx.span_id:016x}"


def run_multicontainer_trace_audit(services: list[str]) -> dict[str, Any]:
    tracer = get_tracer("phase5.multicontainer.trace_audit")

    report: dict[str, Any] = {
        "generated_at_utc": _utc_now(),
        "services": services,
        "status": "fail",
        "checks": {},
    }

    carriers: list[dict[str, str]] = []
    contexts: list[Any] = []
    parents: list[Any] = []

    with tracer.start_as_current_span(f"{services[0]}.root") as root_span:
        root_ctx = root_span.get_span_context()
        contexts.append(root_ctx)
        parents.append(root_span.parent)

        carrier = {}
        inject(carrier)
        carriers.append(carrier)

        for index, service in enumerate(services[1:], start=1):
            token = attach(extract(carrier))
            try:
                with tracer.start_as_current_span(f"{service}.hop_{index}") as child_span:
                    child_ctx = child_span.get_span_context()
                    contexts.append(child_ctx)
                    parents.append(child_span.parent)
                    next_carrier = {}
                    inject(next_carrier)
                    carriers.append(next_carrier)
                    carrier = next_carrier
            finally:
                detach(token)

    checks: dict[str, bool] = {}
    checks["all_boundaries_have_traceparent"] = all(bool(c.get("traceparent")) for c in carriers)
    checks["single_trace_id_across_all_services"] = len({_trace_hex(c) for c in contexts}) == 1

    parent_chain_ok = True
    for idx in range(1, len(contexts)):
        parent = parents[idx]
        expected_parent_span_id = contexts[idx - 1].span_id
        if not parent or parent.span_id != expected_parent_span_id:
            parent_chain_ok = False
            break
    checks["parent_chain_contiguous"] = parent_chain_ok

    report["checks"] = checks
    report["status"] = "pass" if all(checks.values()) else "fail"
    report["trace_ids"] = {services[i]: _trace_hex(contexts[i]) for i in range(len(services))}
    report["span_ids"] = {services[i]: _span_hex(contexts[i]) for i in range(len(services))}
    report["carriers"] = {f"boundary_{i+1}": carriers[i] for i in range(len(carriers))}
    return report


def _write_outputs(report: dict[str, Any], out_json: Path, out_md: Path) -> None:
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# Phase 5 Multi-Container Trace Audit",
        "",
        f"- Generated: {report['generated_at_utc']}",
        f"- Status: {report['status'].upper()}",
        f"- Services: {', '.join(report.get('services', []))}",
        "",
        "## Checks",
    ]
    for name, value in report.get("checks", {}).items():
        lines.append(f"- {name}: {'YES' if value else 'NO'}")
    out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase 5 distributed tracing audit for multi-container paths")
    parser.add_argument(
        "--services",
        nargs="+",
        default=DEFAULT_SERVICES,
        help="Ordered service/container names for propagation path",
    )
    parser.add_argument(
        "--out-json",
        default="reports/phase5/multicontainer_trace_audit_latest.json",
        help="JSON output path",
    )
    parser.add_argument(
        "--out-md",
        default="reports/phase5/multicontainer_trace_audit_latest.md",
        help="Markdown output path",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    setup_tracing(service_name="vo3lkr-phase5-multicontainer-trace-audit")
    try:
        report = run_multicontainer_trace_audit([str(x) for x in args.services])
    finally:
        shutdown_tracing()

    _write_outputs(report, Path(args.out_json), Path(args.out_md))
    print(json.dumps({"status": report["status"], "checks": report["checks"]}))
    return 0 if report["status"] == "pass" else 10


if __name__ == "__main__":
    raise SystemExit(main())

