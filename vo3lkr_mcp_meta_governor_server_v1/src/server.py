from __future__ import annotations

import logging
import os
import sys
from typing import Any

# Add repo root to sys.path for src.tracing
repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if repo_root not in sys.path:
    sys.path.append(repo_root)

try:
    from src.errors import ErrorCategory, ExitCode, wrap_exception
    from src.tracing import trace_operation
except ImportError:
    # Fallback if src is not available
    import contextlib
    from enum import IntEnum

    @contextlib.contextmanager
    def trace_operation(name, attributes=None):
        yield None

    class ErrorCategory(IntEnum):
        UNKNOWN = 0
        CONFIG = 1
        VALIDATION = 2
        RUNTIME = 3
        COMPLIANCE = 4

    class ExitCode(IntEnum):
        SUCCESS = 0
        GENERAL_ERROR = 1
        CONFIG_ERROR = 2
        VALIDATION_ERROR = 3
        RUNTIME_ERROR = 5

    def wrap_exception(e, msg):
        return type(
            "WrappedError",
            (),
            {"message": f"{msg}: {e}", "category": ErrorCategory.UNKNOWN, "exit_code": ExitCode.GENERAL_ERROR},
        )()


from dotenv import load_dotenv  # noqa: E402
from fastmcp import FastMCP  # noqa: E402
from vo3lkr_governor import (  # noqa: E402
    build_intake,
    classify_only,
    gate_only,
    run_governor,
    tail_audit,
)

load_dotenv()

LOG_LEVEL = os.getenv("VO3LKR_LOG_LEVEL", "INFO").upper()
logging.basicConfig(level=LOG_LEVEL)
logger = logging.getLogger("vo3lkr.mcp")

mcp = FastMCP("Vo3lk3r")


def _handle_error(e: Exception, context_msg: str) -> dict[str, Any]:
    """Helper to format errors consistently with the Vo3lkr framework."""
    wrapped = wrap_exception(e, context_msg)
    category_name = wrapped.category.name if hasattr(wrapped.category, "name") else str(wrapped.category)
    return {
        "status": "error",
        "error": str(wrapped.message),
        "category": category_name,
        "exit_code": int(wrapped.exit_code),
    }


@mcp.tool
def vo3lkr_health() -> dict[str, Any]:
    """Health + configuration snapshot (safe, read-only)."""
    with trace_operation("vo3lkr_health"):
        root = os.getenv("VO3LKR_ROOT", "")
        out = os.getenv("VO3LKR_MCP_OUT", "_mcp_out")
        allow = os.getenv("VO3LKR_ALLOW_WRITES", "0")
        return {
            "service": "vo3lkr-mcp-meta-governor",
            "version": "1.0",
            "vo3lkr_root": root,
            "out_dir": out,
            "allow_writes": allow == "1",
        }


@mcp.tool
def governor_classify(
    request: str,
    context: str = "",
    flags: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Classify a case (category + confidence). Read-only."""
    with trace_operation("governor_classify", {"request_len": len(request)}):
        try:
            intake = build_intake(request=request, context=context, flags=flags or {}, asset_paths=[])
            return classify_only(intake)
        except Exception as e:
            return _handle_error(e, "Classification failed")


@mcp.tool
def governor_gate(
    request: str,
    context: str = "",
    flags: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Gate decision only (risk matrix + reasons). Read-only."""
    with trace_operation("governor_gate", {"request_len": len(request)}):
        try:
            intake = build_intake(request=request, context=context, flags=flags or {}, asset_paths=[])
            return gate_only(intake)
        except Exception as e:
            return _handle_error(e, "Gating failed")


@mcp.tool
def governor_run(
    case_id: str,
    request: str,
    context: str = "",
    flags: dict[str, Any] | None = None,
    asset_paths: list[str] | None = None,
    write_outputs: bool = False,
) -> dict[str, Any]:
    """
    Full run: build intake (including file hashes), classify, route, gate, write report, append audit.
    Returns a compact summary + paths.
    """
    with trace_operation("governor_run", {"case_id": case_id, "request_len": len(request)}):
        try:
            intake = build_intake(
                request=request,
                context=context,
                flags=flags or {},
                asset_paths=asset_paths or [],
                case_id=case_id,
            )
            return run_governor(intake=intake, write_outputs=bool(write_outputs))
        except Exception as e:
            return _handle_error(e, "Governor run failed")


@mcp.tool
def audit_tail(case_id: str, n: int = 50) -> dict[str, Any]:
    """Return the last N audit events for a case (read-only)."""
    with trace_operation("audit_tail", {"case_id": case_id, "n": n}):
        try:
            return tail_audit(case_id=case_id, n=int(n))
        except Exception as e:
            return _handle_error(e, "Audit tail failed")


if __name__ == "__main__":
    # Streamable HTTP transport (recommended for remote use)
    mcp.run(transport="http", host="127.0.0.1", port=7331, path="/mcp")
