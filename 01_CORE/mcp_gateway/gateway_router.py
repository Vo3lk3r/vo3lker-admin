from __future__ import annotations

import argparse
import json
import socket
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from gateway_security import check_request

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()
GATEWAY_DIR = ROOT / "01_CORE" / "mcp_gateway"
REGISTRY_FILE = GATEWAY_DIR / "gateway_registry.json"
LOG_DIR = GATEWAY_DIR / "gateway_logs"
LOG_FILE = LOG_DIR / "gateway.log"
PID_FILE = LOG_DIR / "gateway.pid"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _ensure_paths() -> None:
    GATEWAY_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    if not LOG_FILE.exists():
        LOG_FILE.write_text("", encoding="utf-8")


def _load_registry() -> dict[str, Any]:
    payload = _read_json(REGISTRY_FILE, {})
    if not isinstance(payload, dict):
        return {"servers": [], "tool_routes": {}}
    if not isinstance(payload.get("servers"), list):
        payload["servers"] = []
    if not isinstance(payload.get("tool_routes"), dict):
        payload["tool_routes"] = {}
    return payload


def _append_log(agent: str, tool: str, server: str, status: str, reason: str = "") -> None:
    row = {
        "timestamp": _now(),
        "agent": agent,
        "tool": tool,
        "server": server,
        "status": status,
        "reason": reason,
    }
    with LOG_FILE.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=True) + "\n")


def _resolve_server(tool: str, registry: dict[str, Any]) -> str | None:
    tool_routes = registry.get("tool_routes", {})
    if isinstance(tool_routes, dict):
        mapped = tool_routes.get(tool)
        if isinstance(mapped, str) and mapped:
            return mapped

    servers = registry.get("servers", [])
    if isinstance(servers, list):
        for server in servers:
            if not isinstance(server, dict):
                continue
            tools = server.get("tools", [])
            if not isinstance(tools, list):
                continue
            if tool in [str(x) for x in tools]:
                return str(server.get("name", ""))
    return None


def _is_gateway_alive() -> bool:
    if not PID_FILE.exists():
        return False
    try:
        pid = int(PID_FILE.read_text(encoding="utf-8").strip())
    except Exception:
        return False

    try:
        import subprocess

        proc = subprocess.run(
            ["pwsh", "-NoProfile", "-Command", f"Get-Process -Id {pid} | Out-Null"],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        return proc.returncode == 0
    except Exception:
        return False


class RunRequest(BaseModel):
    agent: str = Field(min_length=1, max_length=80)
    tool: str = Field(min_length=1, max_length=120)
    args: dict[str, Any] = Field(default_factory=dict)


app = FastAPI(title="VO3LK3R MCP Gateway", version="1.0.0")


@app.get("/api/mcp/tools")
def api_mcp_tools() -> dict[str, Any]:
    registry = _load_registry()
    servers = registry.get("servers", [])
    rows: list[dict[str, Any]] = []
    for server in servers:
        if not isinstance(server, dict):
            continue
        rows.append(
            {
                "name": str(server.get("name", "")),
                "category": str(server.get("category", "")),
                "status": str(server.get("status", "disabled")),
                "tools": server.get("tools", []),
            }
        )
    return {"servers": rows, "tool_routes": registry.get("tool_routes", {})}


@app.get("/api/mcp/status")
def api_mcp_status() -> dict[str, Any]:
    registry = _load_registry()
    servers = registry.get("servers", [])
    enabled = [s for s in servers if isinstance(s, dict) and str(s.get("status", "")).lower() == "enabled"]
    return {
        "timestamp": _now(),
        "gateway_alive": _is_gateway_alive(),
        "host": socket.gethostname(),
        "total_servers": len(servers),
        "enabled_servers": len(enabled),
    }


@app.post("/api/mcp/run")
def api_mcp_run(payload: RunRequest) -> dict[str, Any]:
    registry = _load_registry()
    tool = payload.tool.strip()
    server = _resolve_server(tool, registry)

    if not server:
        _append_log(payload.agent, tool, "unmapped", "error", "no_route")
        raise HTTPException(status_code=400, detail="No MCP server route for tool")

    allowed, reason = check_request(tool, payload.args)
    if not allowed:
        _append_log(payload.agent, tool, server, "blocked", reason)
        raise HTTPException(status_code=403, detail=f"Blocked by gateway security: {reason}")

    _append_log(payload.agent, tool, server, "accepted", "routed")
    return {
        "ok": True,
        "timestamp": _now(),
        "agent": payload.agent,
        "tool": tool,
        "server": server,
        "status": "accepted",
        "note": "Gateway routed request. Upstream MCP execution is delegated.",
    }


def main() -> int:
    _ensure_paths()

    parser = argparse.ArgumentParser(description="VO3LK3R MCP Gateway API")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8795)
    args = parser.parse_args()

    PID_FILE.write_text(str(__import__("os").getpid()), encoding="ascii")

    import uvicorn

    uvicorn.run(app, host=args.host, port=args.port, log_level="info")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
