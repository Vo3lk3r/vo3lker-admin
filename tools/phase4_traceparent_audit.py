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

# Ensure repo root is importable when running as a script from tools/.
REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.tracing import get_tracer, setup_tracing, shutdown_tracing


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _hex_trace_id(span_ctx: Any) -> str:
    return f"{span_ctx.trace_id:032x}"


def _hex_span_id(span_ctx: Any) -> str:
    return f"{span_ctx.span_id:016x}"


def main() -> int:
    parser = argparse.ArgumentParser(description="TRACEPARENT propagation audit across agent boundaries")
    parser.add_argument("--out-json", default="reports/phase4/traceparent_audit_2026-02-28.json")
    parser.add_argument("--out-md", default="reports/phase4/traceparent_audit_2026-02-28.md")
    args = parser.parse_args()

    setup_tracing(service_name="vo3lkr-phase4-traceparent-audit")
    tracer = get_tracer("phase4.traceparent.audit")

    report: dict[str, Any] = {
        "generated_at_utc": _utc_now(),
        "status": "fail",
    }

    try:
        carrier_1: dict[str, str] = {}
        carrier_2: dict[str, str] = {}

        with tracer.start_as_current_span("orchestrator.root") as root_span:
            root_ctx = root_span.get_span_context()
            inject(carrier_1)

            token_1 = attach(extract(carrier_1))
            try:
                with tracer.start_as_current_span("agent.compliance") as compliance_span:
                    comp_ctx = compliance_span.get_span_context()
                    comp_parent = compliance_span.parent
                    inject(carrier_2)
            finally:
                detach(token_1)

            token_2 = attach(extract(carrier_2))
            try:
                with tracer.start_as_current_span("agent.content_build") as content_span:
                    content_ctx = content_span.get_span_context()
                    content_parent = content_span.parent
            finally:
                detach(token_2)

        checks = {
            "traceparent_present_boundary_1": bool(carrier_1.get("traceparent")),
            "traceparent_present_boundary_2": bool(carrier_2.get("traceparent")),
            "same_trace_id_root_to_compliance": root_ctx.trace_id == comp_ctx.trace_id,
            "same_trace_id_root_to_content": root_ctx.trace_id == content_ctx.trace_id,
            "compliance_parent_is_root": bool(comp_parent and comp_parent.span_id == root_ctx.span_id),
            "content_parent_is_compliance": bool(content_parent and content_parent.span_id == comp_ctx.span_id),
        }
        passed = all(checks.values())

        report.update(
            {
                "status": "pass" if passed else "fail",
                "checks": checks,
                "trace_ids": {
                    "root": _hex_trace_id(root_ctx),
                    "compliance": _hex_trace_id(comp_ctx),
                    "content_build": _hex_trace_id(content_ctx),
                },
                "span_ids": {
                    "root": _hex_span_id(root_ctx),
                    "compliance": _hex_span_id(comp_ctx),
                    "content_build": _hex_span_id(content_ctx),
                },
                "carriers": {
                    "boundary_1": carrier_1,
                    "boundary_2": carrier_2,
                },
            }
        )
    finally:
        shutdown_tracing()

    out_json = Path(args.out_json)
    out_md = Path(args.out_md)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    md = [
        "# TRACEPARENT Audit",
        "",
        f"- Generated: {report['generated_at_utc']}",
        f"- Status: {report['status'].upper()}",
        "",
        "## Checks",
    ]
    for k, v in report.get("checks", {}).items():
        md.append(f"- {k}: {'YES' if v else 'NO'}")
    out_md.write_text("\n".join(md) + "\n", encoding="utf-8")

    print(json.dumps({"status": report["status"], "checks": report.get("checks", {})}))
    return 0 if report["status"] == "pass" else 10


if __name__ == "__main__":
    raise SystemExit(main())
