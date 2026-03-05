from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


class ToolIntelligence:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.registry_candidates = [
            self.root / "01_CORE" / "mcp_supernode" / "mcp_registry.json",
            self.root / "01_CORE" / "mcp_gateway" / "gateway_registry.json",
            self.root / "01_CORE" / "mcp" / "mcp_registry.json",
        ]
        self.base = self.root / "01_CORE" / "agent_brain" / "tool_intelligence"
        self.cache_file = self.base / "tool_cache.json"
        self.log_file = self.root / "01_CORE" / "agent_brain" / "brain_logs" / "agent_brain.log"
        self.base.mkdir(parents=True, exist_ok=True)
        if not self.cache_file.exists():
            self.cache_file.write_text("{}\n", encoding="utf-8")

    def _now(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def _log(self, action: str, payload: dict[str, Any]) -> None:
        row = {"timestamp": self._now(), "engine": "tool_intelligence", "action": action, **payload}
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")

    def _read_registry(self) -> dict[str, Any]:
        for path in self.registry_candidates:
            if not path.exists():
                continue
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    return data
            except Exception:
                continue
        return {"servers": [], "tool_routes": {}}

    def _normalize_catalog(self, registry: dict[str, Any]) -> dict[str, list[str]]:
        catalog: dict[str, list[str]] = {}
        servers = registry.get("servers", []) if isinstance(registry, dict) else []
        if isinstance(servers, list):
            for server in servers:
                if not isinstance(server, dict):
                    continue
                name = str(server.get("name", ""))
                tools = [str(x) for x in server.get("tools", []) if isinstance(x, str)]
                if name:
                    catalog[name] = tools
        return catalog

    def available_tools(self) -> dict[str, list[str]]:
        catalog = self._normalize_catalog(self._read_registry())
        self.cache_file.write_text(json.dumps(catalog, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
        return catalog

    def select_tools(self, task: str, reasoning: dict[str, Any] | None = None) -> list[str]:
        text = task.lower()
        picks: list[str] = []
        if "file" in text or "read" in text or "write" in text:
            picks.append("filesystem")
        if "search" in text or "web" in text or "lookup" in text:
            picks.append("search")
        if "browser" in text or "page" in text or "ui" in text:
            picks.append("playwright")
        if "vector" in text or "embedding" in text or "memory" in text:
            picks.append("qdrant")
        if "sandbox" in text or "execute" in text:
            picks.append("sandbox")

        catalog = self.available_tools()
        valid = [tool for tool in picks if tool in catalog]
        if not valid:
            valid = list(catalog.keys())[:2]

        self._log("select_tools", {"task": task[:120], "selected": valid, "reasoning_keys": list((reasoning or {}).keys())})
        return valid
