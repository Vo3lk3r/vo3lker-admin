from __future__ import annotations

import json
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from safety_guard import SafetyGuard

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


class ToolExecutor:
    def __init__(
        self,
        root: Path = ROOT,
        gateway_url: str = "http://127.0.0.1:8797/api/mcp/run",
    ) -> None:
        self.root = root.resolve()
        self.gateway_url = gateway_url
        self.safety_guard = SafetyGuard(self.root)
        self.allowed_tools = {"read_file", "search", "browser", "vector_query", "filesystem", "playwright", "qdrant"}

    def execute(self, agent_id: str, tool: str, args: dict[str, Any], session_id: str = "") -> dict[str, Any]:
        tool_name = str(tool).strip()
        if tool_name not in self.allowed_tools:
            return {
                "ok": False,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "status": "blocked",
                "reason": "tool_not_allowlisted",
            }

        allowed, reason = self.safety_guard.validate_action(tool_name, args)
        if not allowed:
            return {
                "ok": False,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "status": "blocked",
                "reason": reason,
            }

        body = {
            "agent": agent_id,
            "tool": tool_name,
            "args": args,
            "session_id": session_id or f"{agent_id}:runtime",
            "context": {"source": "agent_runtime"},
        }

        req = urllib.request.Request(
            self.gateway_url,
            data=json.dumps(body, ensure_ascii=True).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
                if not isinstance(payload, dict):
                    return {"ok": False, "status": "error", "reason": "invalid_gateway_response"}
                return payload
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace") if hasattr(exc, "read") else str(exc)
            return {"ok": False, "status": "http_error", "code": exc.code, "reason": detail[:500]}
        except Exception as exc:
            return {"ok": False, "status": "error", "reason": str(exc)}
