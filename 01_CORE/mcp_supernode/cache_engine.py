from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()
CACHE_DIR = ROOT / "01_CORE" / "mcp_supernode" / "cache"
CACHE_FILE = CACHE_DIR / "tool_metadata_cache.json"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class CacheEngine:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.cache_dir = self.root / "01_CORE" / "mcp_supernode" / "cache"
        self.cache_file = self.cache_dir / "tool_metadata_cache.json"
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _read(self) -> dict[str, Any]:
        if not self.cache_file.exists():
            return {"updated_at": "", "tools": {}, "servers": {}}
        try:
            payload = json.loads(self.cache_file.read_text(encoding="utf-8"))
            return payload if isinstance(payload, dict) else {"updated_at": "", "tools": {}, "servers": {}}
        except Exception:
            return {"updated_at": "", "tools": {}, "servers": {}}

    def _write(self, payload: dict[str, Any]) -> None:
        self.cache_file.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    def warm_from_registry(self, registry: dict[str, Any]) -> dict[str, Any]:
        servers = registry.get("servers", []) if isinstance(registry, dict) else []
        if not isinstance(servers, list):
            servers = []

        tool_map: dict[str, dict[str, Any]] = {}
        server_map: dict[str, dict[str, Any]] = {}

        for server in servers:
            if not isinstance(server, dict):
                continue
            name = str(server.get("name", ""))
            server_map[name] = {
                "category": str(server.get("category", "")),
                "status": str(server.get("status", "disabled")),
                "tools": [str(x) for x in server.get("tools", []) if isinstance(x, str)],
            }
            for tool in server_map[name]["tools"]:
                tool_map[tool] = {"server": name, "category": server_map[name]["category"]}

        payload = {"updated_at": _now(), "tools": tool_map, "servers": server_map}
        self._write(payload)
        return payload

    def get(self) -> dict[str, Any]:
        return self._read()
