from __future__ import annotations

import os
import logging
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from fastmcp import FastMCP

from vo3lkr_governor import (
    build_intake,
    run_governor,
    classify_only,
    gate_only,
    tail_audit,
)

load_dotenv()

LOG_LEVEL = os.getenv("VO3LKR_LOG_LEVEL", "INFO").upper()
logging.basicConfig(level=LOG_LEVEL)
logger = logging.getLogger("vo3lkr.mcp")

mcp = FastMCP("Vo3lk3r")

@mcp.tool
def vo3lkr_health() -> Dict[str, Any]:
    """Health + configuration snapshot (safe, read-only)."""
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
    flags: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Classify a case (category + confidence). Read-only."""
    intake = build_intake(request=request, context=context, flags=flags or {}, asset_paths=[])
    return classify_only(intake)

@mcp.tool
def governor_gate(
    request: str,
    context: str = "",
    flags: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Gate decision only (risk matrix + reasons). Read-only."""
    intake = build_intake(request=request, context=context, flags=flags or {}, asset_paths=[])
    return gate_only(intake)

@mcp.tool
def governor_run(
    case_id: str,
    request: str,
    context: str = "",
    flags: Optional[Dict[str, Any]] = None,
    asset_paths: Optional[List[str]] = None,
    write_outputs: bool = False,
) -> Dict[str, Any]:
    """
    Full run: build intake (including file hashes), classify, route, gate, write report, append audit.
    Returns a compact summary + paths.
    """
    intake = build_intake(
        request=request,
        context=context,
        flags=flags or {},
        asset_paths=asset_paths or [],
        case_id=case_id,
    )
    return run_governor(intake=intake, write_outputs=bool(write_outputs))

@mcp.tool
def audit_tail(case_id: str, n: int = 50) -> Dict[str, Any]:
    """Return the last N audit events for a case (read-only)."""
    return tail_audit(case_id=case_id, n=int(n))

if __name__ == "__main__":
    # Streamable HTTP transport (recommended for remote use)
    mcp.run(transport="http", host="127.0.0.1", port=7331, path="/mcp")
