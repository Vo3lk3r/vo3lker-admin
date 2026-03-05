from __future__ import annotations

import argparse
import socket
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from router_engine import RouterEngine
from security_guard import validate_request
from session_manager import SessionManager
from telemetry_engine import TelemetryEngine

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()
SUPERNODE_DIR = ROOT / "01_CORE" / "mcp_supernode"

router_engine = RouterEngine(ROOT)
session_manager = SessionManager(ROOT)
telemetry_engine = TelemetryEngine(ROOT)

app = FastAPI(title="VO3LK3R MCP Supernode", version="1.0.0")


class MCPRunRequest(BaseModel):
    agent: str = Field(min_length=1, max_length=80)
    tool: str = Field(min_length=1, max_length=120)
    args: dict[str, Any] = Field(default_factory=dict)
    session_id: str | None = None
    context: dict[str, Any] = Field(default_factory=dict)


@app.get("/api/mcp/tools")
def api_mcp_tools() -> dict[str, Any]:
    return router_engine.tools_snapshot()


@app.get("/api/mcp/status")
def api_mcp_status() -> dict[str, Any]:
    snap = router_engine.status_snapshot()
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "host": socket.gethostname(),
        "root": str(ROOT),
        **snap,
        "recent_telemetry": telemetry_engine.recent(limit=20),
    }


@app.post("/api/mcp/run")
def api_mcp_run(payload: MCPRunRequest) -> dict[str, Any]:
    started = time.perf_counter()

    session = session_manager.get_or_create(agent=payload.agent, session_id=payload.session_id)
    effective_session_id = str(session.get("session_id"))

    allowed, reason = validate_request(payload.tool, payload.args)
    if not allowed:
        latency = (time.perf_counter() - started) * 1000.0
        telemetry_engine.log(payload.tool, "blocked", latency, "blocked", agent=payload.agent)
        session_manager.update_usage(
            effective_session_id,
            {"last_tool": payload.tool, "last_status": "blocked", "block_reason": reason},
            {"tool": payload.tool, "args": payload.args, "reason": reason},
        )
        raise HTTPException(status_code=403, detail=f"blocked_by_security:{reason}")

    server = router_engine.route(payload.tool)
    if not server:
        latency = (time.perf_counter() - started) * 1000.0
        telemetry_engine.log(payload.tool, "unmapped", latency, "error", agent=payload.agent)
        session_manager.update_usage(
            effective_session_id,
            {"last_tool": payload.tool, "last_status": "unmapped"},
            {"tool": payload.tool, "args": payload.args},
        )
        raise HTTPException(status_code=400, detail="no_server_route")

    latency = (time.perf_counter() - started) * 1000.0
    telemetry_row = telemetry_engine.log(payload.tool, server, latency, "accepted", agent=payload.agent)

    merged_context = dict(payload.context)
    merged_context.update({"last_tool": payload.tool, "last_server": server, "last_status": "accepted"})
    updated_session = session_manager.update_usage(effective_session_id, merged_context, {"tool": payload.tool, "args": payload.args})

    return {
        "ok": True,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "agent": payload.agent,
        "session_id": effective_session_id,
        "tool": payload.tool,
        "server": server,
        "status": "accepted",
        "latency_ms": telemetry_row["latency"],
        "session": {
            "updated_at": updated_session.get("updated_at", ""),
            "tokens_used": int(updated_session.get("tokens_used", 0)),
        },
        "note": "Supernode routed request. Upstream MCP execution is delegated.",
    }


def main() -> int:
    import uvicorn

    parser = argparse.ArgumentParser(description="VO3LK3R MCP Supernode Gateway")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8797)
    args = parser.parse_args()

    SUPERNODE_DIR.mkdir(parents=True, exist_ok=True)
    uvicorn.run(app, host=args.host, port=args.port, log_level="info")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
