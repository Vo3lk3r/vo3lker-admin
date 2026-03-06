from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from .policy_engine import PolicyEngine
except ImportError:
    from policy_engine import PolicyEngine

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


class ToolExecutor:
    DEFAULT_GATEWAY_URL = "http://127.0.0.1:8797/api/mcp/run"

    def __init__(
        self,
        root: Path = ROOT,
        gateway_url: str | None = None,
    ) -> None:
        self.root = root.resolve()
        self.gateway_url = gateway_url or os.environ.get("VO3LKR_AGENT_KERNEL_GATEWAY", self.DEFAULT_GATEWAY_URL)
        self.policy = PolicyEngine(self.root)
        self.allowlist = {"filesystem", "search", "playwright", "qdrant", "sandbox", "read_file", "browser", "vector_query"}

    def execute(self, agent: str, tool: str, args: dict[str, Any], approval_token: str = "") -> dict[str, Any]:
        if tool not in self.allowlist:
            return {"ok": False, "timestamp": datetime.now(timezone.utc).isoformat(), "status": "blocked", "reason": "tool_not_allowlisted"}

        allowed, reason = self.policy.validate_tool_usage(tool, args, approval_token)
        if not allowed:
            return {"ok": False, "timestamp": datetime.now(timezone.utc).isoformat(), "status": "blocked", "reason": reason}

        body = {
            "agent": agent,
            "tool": tool,
            "args": args,
            "session_id": f"{agent}:kernel",
            "context": {"source": "agent_kernel"},
        }
        req = urllib.request.Request(
            self.gateway_url,
            data=json.dumps(body, ensure_ascii=True).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data if isinstance(data, dict) else {"ok": False, "status": "error", "reason": "invalid_response"}
        except urllib.error.URLError as exc:
            reason = getattr(exc, "reason", exc)
            return {
                "ok": False,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "status": "gateway_unavailable",
                "reason": str(reason),
                "gateway_url": self.gateway_url,
            }
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace") if hasattr(exc, "read") else str(exc)
            return {"ok": False, "status": "http_error", "code": exc.code, "reason": detail[:400]}
        except Exception as exc:
            return {"ok": False, "status": "error", "reason": str(exc)}
