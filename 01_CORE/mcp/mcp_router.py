from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()
MCP_DIR = ROOT / "01_CORE" / "mcp"
REGISTRY_FILE = MCP_DIR / "mcp_registry.json"
ROUTER_LOG = MCP_DIR / "logs" / "mcp_router.log"


class MCPRouter:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.registry_file = (self.root / "01_CORE" / "mcp" / "mcp_registry.json").resolve()
        self.log_file = (self.root / "01_CORE" / "mcp" / "logs" / "mcp_router.log").resolve()
        self._ensure_under_root(self.registry_file)
        self._ensure_under_root(self.log_file)
        self.log_file.parent.mkdir(parents=True, exist_ok=True)

    def _ensure_under_root(self, path: Path) -> Path:
        resolved = path.resolve()
        if resolved != self.root and self.root not in resolved.parents:
            raise ValueError(f"Path outside sandbox root: {resolved}")
        return resolved

    def _read_registry(self) -> dict[str, Any]:
        data = json.loads(self.registry_file.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Registry must be a JSON object")
        servers = data.get("servers", [])
        if not isinstance(servers, list):
            raise ValueError("Registry field 'servers' must be a list")
        return data

    def _log(self, tool: str, server: str, status: str, reason: str = "") -> None:
        row = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "tool": tool,
            "server": server,
            "status": status,
            "reason": reason,
        }
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")

    def detect_tool(self, tool_request: Any) -> str:
        if isinstance(tool_request, dict):
            for key in ("tool", "tool_name", "name", "id"):
                value = tool_request.get(key)
                if isinstance(value, str) and value.strip():
                    return value.strip().lower()
            return ""
        if isinstance(tool_request, str):
            return tool_request.strip().lower()
        return ""

    def route(self, tool_request: Any) -> dict[str, Any]:
        tool = self.detect_tool(tool_request)
        if not tool:
            self._log(tool="<empty>", server="none", status="error", reason="empty_tool_request")
            return {"ok": False, "tool": "", "server": None, "status": "error", "reason": "empty_tool_request"}

        registry = self._read_registry()
        servers = registry.get("servers", [])

        selected: dict[str, Any] | None = None
        fallback: dict[str, Any] | None = None

        for server in servers:
            if not isinstance(server, dict):
                continue
            if str(server.get("name", "")) == "sequential_thinking_mcp":
                fallback = server
            if str(server.get("status", "disabled")).lower() != "enabled":
                continue
            prefixes = server.get("tool_prefixes", [])
            if not isinstance(prefixes, list):
                continue
            if any(tool.startswith(str(prefix).lower()) for prefix in prefixes):
                selected = server
                break

        if selected is None:
            selected = fallback

        if selected is None:
            self._log(tool=tool, server="none", status="unrouted", reason="no_matching_server")
            return {"ok": False, "tool": tool, "server": None, "status": "unrouted", "reason": "no_matching_server"}

        server_name = str(selected.get("name", "unknown"))
        self._log(tool=tool, server=server_name, status="routed")
        return {
            "ok": True,
            "tool": tool,
            "server": server_name,
            "category": str(selected.get("category", "")),
            "status": "routed",
            "command": selected.get("command", []),
            "port": selected.get("port"),
            "network_required": bool(selected.get("network_required", False)),
        }


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="VO3LK3R MCP Router")
    parser.add_argument("--tool", default="", help="Tool request name, e.g. 'github.create_issue'")
    args = parser.parse_args()

    router = MCPRouter()
    result = router.route(args.tool)
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
