from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any

try:
    from .root_config import ROOT
except ImportError:
    from root_config import ROOT


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class AgentLifecycle:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.base = self.root / "01_CORE" / "agent_kernel" / "lifecycle"
        self.file = self.base / "agents.json"
        self.base.mkdir(parents=True, exist_ok=True)
        if not self.file.exists():
            self.file.write_text("[]\n", encoding="utf-8")

    def _read(self) -> list[dict[str, Any]]:
        try:
            data = json.loads(self.file.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def _write(self, rows: list[dict[str, Any]]) -> None:
        self.file.write_text(json.dumps(rows, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    def create_agent(self, name: str, role: str, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
        rows = self._read()
        agent = {
            "agent_id": f"agk_{uuid.uuid4().hex[:10]}",
            "name": name,
            "role": role,
            "status": "created",
            "created_at": _now(),
            "updated_at": _now(),
            "metadata": metadata or {},
            "heartbeat": "",
        }
        rows.append(agent)
        self._write(rows)
        return agent

    def start_agent(self, agent_id: str) -> dict[str, Any] | None:
        return self._set_state(agent_id, "running")

    def stop_agent(self, agent_id: str, reason: str = "manual_stop") -> dict[str, Any] | None:
        row = self._set_state(agent_id, "stopped")
        if row is not None:
            row["stop_reason"] = reason
            rows = self._read()
            for item in rows:
                if item.get("agent_id") == agent_id:
                    item.update(row)
                    break
            self._write(rows)
        return row

    def restart_agent(self, agent_id: str) -> dict[str, Any] | None:
        row = self._set_state(agent_id, "running")
        if row is not None:
            row["restarted_at"] = _now()
            rows = self._read()
            for item in rows:
                if item.get("agent_id") == agent_id:
                    item.update(row)
                    break
            self._write(rows)
        return row

    def heartbeat(self, agent_id: str) -> dict[str, Any] | None:
        rows = self._read()
        for item in rows:
            if item.get("agent_id") == agent_id:
                item["heartbeat"] = _now()
                item["updated_at"] = _now()
                self._write(rows)
                return item
        return None

    def _set_state(self, agent_id: str, state: str) -> dict[str, Any] | None:
        rows = self._read()
        for item in rows:
            if item.get("agent_id") == agent_id:
                item["status"] = state
                item["updated_at"] = _now()
                self._write(rows)
                return item
        return None

    def list_agents(self) -> list[dict[str, Any]]:
        return self._read()
