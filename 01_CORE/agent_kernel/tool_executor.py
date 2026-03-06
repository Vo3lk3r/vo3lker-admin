from __future__ import annotations

import json
import os
import sys
import socket
import urllib.error
import urllib.request
from datetime import datetime, timezone
from urllib.parse import urlparse
from typing import Any

try:
    from .root_config import ROOT
    from .policy_engine import PolicyEngine
except ImportError:
    from root_config import ROOT
    from policy_engine import PolicyEngine

try:
    from ..tool_execution.browser_tool import run_browser_tool
    from ..tool_execution.filesystem_tool import manage_filesystem
except ImportError:
    try:
        from tool_execution.browser_tool import run_browser_tool
        from tool_execution.filesystem_tool import manage_filesystem
    except ImportError:
        tool_execution_root = ROOT / "01_CORE" / "tool_execution"
        if str(tool_execution_root) not in sys.path:
            sys.path.insert(0, str(tool_execution_root))
        try:
            from browser_tool import run_browser_tool
            from filesystem_tool import manage_filesystem
        except ImportError:
            run_browser_tool = None
            manage_filesystem = None


class ToolExecutor:
    DEFAULT_GATEWAY_URL = "http://127.0.0.1:8797/api/mcp/run"
    LOCAL_TOOLS = frozenset({"read_file", "filesystem", "browser"})
    GATEWAY_TOOLS = frozenset({"search", "playwright", "qdrant", "vector_query", "sandbox"})
    ALLOWLIST = LOCAL_TOOLS | GATEWAY_TOOLS

    def __init__(
        self,
        root: Path = ROOT,
        gateway_url: str | None = None,
    ) -> None:
        self.root = root.resolve()
        self.gateway_url = gateway_url or os.environ.get("VO3LKR_AGENT_KERNEL_GATEWAY", self.DEFAULT_GATEWAY_URL)
        self.policy = PolicyEngine(self.root)
        self.allowlist = set(self.ALLOWLIST)

    def _timestamp(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def _gateway_reachable(self) -> bool:
        try:
            parsed = urlparse(self.gateway_url)
            host = parsed.hostname
            port = parsed.port
            if not host or not port:
                return False
            with socket.create_connection((host, port), timeout=1.5):
                return True
        except OSError:
            return False

    def capabilities(self) -> dict[str, Any]:
        return {
            "timestamp": self._timestamp(),
            "root": str(self.root),
            "gateway_url": self.gateway_url,
            "gateway_reachable": self._gateway_reachable(),
            "local_tools": sorted(self.LOCAL_TOOLS),
            "gateway_tools": sorted(self.GATEWAY_TOOLS),
            "allowlist": sorted(self.allowlist),
        }

    def _run_local_tool(self, tool: str, args: dict[str, Any]) -> dict[str, Any] | None:
        if tool in self.GATEWAY_TOOLS - {"sandbox"}:
            return {
                "ok": False,
                "status": "gateway_required",
                "tool": tool,
                "mode": "no_local_fallback",
                "reason": f"{tool}_not_locally_supported",
            }

        if tool == "sandbox":
            return {
                "ok": False,
                "status": "gateway_required",
                "tool": tool,
                "mode": "no_local_fallback",
                "reason": "sandbox_not_locally_supported",
            }

        if tool == "read_file":
            if manage_filesystem is None:
                return {"ok": False, "status": "local_tool_unavailable", "reason": "filesystem_tool_missing"}
            path = str(args.get("path") or args.get("file") or args.get("filepath") or "").strip()
            if not path:
                return {"ok": False, "status": "invalid_args", "reason": "missing_path"}
            result = manage_filesystem(self.root, "read", path)
            return {
                "ok": bool(result.get("ok")),
                "status": "ok" if result.get("ok") else "failed",
                "tool": tool,
                "mode": "local_fallback",
                "result": result,
            }

        if tool == "filesystem":
            if manage_filesystem is None:
                return {"ok": False, "status": "local_tool_unavailable", "reason": "filesystem_tool_missing"}
            action = str(args.get("action", "")).strip()
            path = str(args.get("path") or "").strip()
            if not action or not path:
                return {"ok": False, "status": "invalid_args", "reason": "missing_action_or_path"}
            result = manage_filesystem(self.root, action, path, str(args.get("content", "")))
            return {
                "ok": bool(result.get("ok")),
                "status": "ok" if result.get("ok") else "failed",
                "tool": tool,
                "mode": "local_fallback",
                "result": result,
            }

        if tool == "browser":
            if run_browser_tool is None:
                return {"ok": False, "status": "local_tool_unavailable", "reason": "browser_tool_missing"}
            url = str(args.get("url", "")).strip()
            if not url:
                return {"ok": False, "status": "invalid_args", "reason": "missing_url"}
            result = run_browser_tool(url)
            return {
                "ok": bool(result.get("ok")),
                "status": "ok" if result.get("ok") else "failed",
                "tool": tool,
                "mode": "local_fallback",
                "result": result,
            }

        return None

    def execute(self, agent: str, tool: str, args: dict[str, Any], approval_token: str = "") -> dict[str, Any]:
        if tool not in self.allowlist:
            return {"ok": False, "timestamp": self._timestamp(), "status": "blocked", "reason": "tool_not_allowlisted"}

        allowed, reason = self.policy.validate_tool_usage(tool, args, approval_token)
        if not allowed:
            return {"ok": False, "timestamp": self._timestamp(), "status": "blocked", "reason": reason}

        local_result = self._run_local_tool(tool, args)
        if local_result is not None:
            local_result["timestamp"] = self._timestamp()
            return local_result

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
                "timestamp": self._timestamp(),
                "status": "gateway_unavailable",
                "reason": str(reason),
                "gateway_url": self.gateway_url,
            }
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace") if hasattr(exc, "read") else str(exc)
            return {"ok": False, "status": "http_error", "code": exc.code, "reason": detail[:400]}
        except Exception as exc:
            return {"ok": False, "status": "error", "reason": str(exc)}
