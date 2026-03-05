from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from cache_engine import CacheEngine

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


class RouterEngine:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.registry_file = self.root / "01_CORE" / "mcp_supernode" / "mcp_registry.json"
        self.cache = CacheEngine(self.root)

    def load_registry(self) -> dict[str, Any]:
        try:
            payload = json.loads(self.registry_file.read_text(encoding="utf-8"))
            if not isinstance(payload, dict):
                return {"servers": [], "tool_routes": {}}
            if not isinstance(payload.get("servers"), list):
                payload["servers"] = []
            if not isinstance(payload.get("tool_routes"), dict):
                payload["tool_routes"] = {}
            return payload
        except Exception:
            return {"servers": [], "tool_routes": {}}

    def route(self, tool: str) -> str | None:
        registry = self.load_registry()
        self.cache.warm_from_registry(registry)

        tool_routes = registry.get("tool_routes", {})
        if isinstance(tool_routes, dict):
            direct = tool_routes.get(tool)
            if isinstance(direct, str) and direct:
                return direct

        for server in registry.get("servers", []):
            if not isinstance(server, dict):
                continue
            if str(server.get("status", "disabled")).lower() != "enabled":
                continue
            tools = server.get("tools", [])
            if not isinstance(tools, list):
                continue
            if tool in [str(x) for x in tools]:
                return str(server.get("name", ""))

        return None

    def tools_snapshot(self) -> dict[str, Any]:
        registry = self.load_registry()
        cache = self.cache.warm_from_registry(registry)
        return {
            "servers": registry.get("servers", []),
            "tool_routes": registry.get("tool_routes", {}),
            "cache": cache,
        }

    def status_snapshot(self) -> dict[str, Any]:
        registry = self.load_registry()
        servers = registry.get("servers", []) if isinstance(registry, dict) else []
        enabled = [x for x in servers if isinstance(x, dict) and str(x.get("status", "")).lower() == "enabled"]
        return {
            "total_servers": len(servers),
            "enabled_servers": len(enabled),
        }
