from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class SelfObserver:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.base = self.root / "01_CORE" / "system_consciousness" / "observation"
        self.snapshots_file = self.base / "snapshots.json"
        self.log_file = self.root / "01_CORE" / "system_consciousness" / "consciousness.log"
        self.base.mkdir(parents=True, exist_ok=True)
        if not self.snapshots_file.exists():
            self.snapshots_file.write_text("[]\n", encoding="utf-8")

    def _read_json(self, path: Path, default: Any) -> Any:
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return default

    def _write_json(self, path: Path, value: Any) -> None:
        path.write_text(json.dumps(value, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    def _append_log(self, action: str, payload: dict[str, Any]) -> None:
        row = {"timestamp": _now(), "engine": "self_observer", "action": action, **payload}
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")

    def _safe_load(self, rel_path: str, default: Any) -> Any:
        path = (self.root / rel_path).resolve()
        if path != self.root and self.root not in path.parents:
            return default
        return self._read_json(path, default)

    def observe(self) -> dict[str, Any]:
        agents = self._safe_load("01_CORE/agent_runtime/agent_manager/agents.json", [])
        tasks = self._safe_load("01_CORE/agent_runtime/task_scheduler/task_queue.json", [])
        mcp_status = self._safe_load("01_CORE/mcp/logs/mcp_status.json", {})
        supernode_world = self._safe_load("01_CORE/agent_brain/world_model/world_model.json", {})

        agents = agents if isinstance(agents, list) else []
        tasks = tasks if isinstance(tasks, list) else []

        snapshot = {
            "timestamp": _now(),
            "agents": {
                "total": len(agents),
                "running": len([a for a in agents if isinstance(a, dict) and a.get("status") == "running"]),
            },
            "tasks": {
                "total": len(tasks),
                "queued": len([t for t in tasks if isinstance(t, dict) and t.get("status") == "queued"]),
                "failed": len([t for t in tasks if isinstance(t, dict) and t.get("status") == "failed"]),
            },
            "tools": {
                "mcp_total_servers": int(mcp_status.get("total_servers", 0)) if isinstance(mcp_status, dict) else 0,
                "mcp_healthy": int(mcp_status.get("healthy_servers", 0)) if isinstance(mcp_status, dict) else 0,
            },
            "system_status": {
                "brain_entities": len(supernode_world.get("entities", [])) if isinstance(supernode_world, dict) and isinstance(supernode_world.get("entities", []), list) else 0,
                "brain_relations": len(supernode_world.get("relations", [])) if isinstance(supernode_world, dict) and isinstance(supernode_world.get("relations", []), list) else 0,
            },
        }

        history = self._read_json(self.snapshots_file, [])
        if not isinstance(history, list):
            history = []
        history.append(snapshot)
        self._write_json(self.snapshots_file, history[-500:])
        self._append_log("observe", {"agents_total": snapshot["agents"]["total"], "tasks_total": snapshot["tasks"]["total"]})
        return snapshot
