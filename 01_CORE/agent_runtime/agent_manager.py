from __future__ import annotations

import json
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class AgentManager:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self._lock = threading.Lock()

        self.base_dir = self.root / "01_CORE" / "agent_runtime" / "agent_manager"
        self.agents_file = self.base_dir / "agents.json"
        self.log_file = self.root / "01_CORE" / "agent_runtime" / "runtime_logs" / "agent_runtime.log"

        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        if not self.agents_file.exists():
            self.agents_file.write_text("[]\n", encoding="utf-8")
        if not self.log_file.exists():
            self.log_file.write_text("", encoding="utf-8")

    def _read(self) -> list[dict[str, Any]]:
        try:
            payload = json.loads(self.agents_file.read_text(encoding="utf-8"))
            return payload if isinstance(payload, list) else []
        except Exception:
            return []

    def _write(self, rows: list[dict[str, Any]]) -> None:
        self.agents_file.write_text(json.dumps(rows, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    def _log(self, event: str, payload: dict[str, Any]) -> None:
        row = {"timestamp": _now(), "event": event, **payload}
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")

    def create_agent(self, name: str, role: str, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
        with self._lock:
            rows = self._read()
            agent = {
                "agent_id": f"agt_{uuid.uuid4().hex[:10]}",
                "name": name,
                "role": role,
                "status": "created",
                "created_at": _now(),
                "updated_at": _now(),
                "heartbeat": "",
                "metadata": metadata or {},
            }
            rows.append(agent)
            self._write(rows)
            self._log("create_agent", {"agent_id": agent["agent_id"], "name": name})
            return agent

    def start_agent(self, agent_id: str) -> dict[str, Any] | None:
        with self._lock:
            rows = self._read()
            for item in rows:
                if item.get("agent_id") != agent_id:
                    continue
                item["status"] = "running"
                item["heartbeat"] = _now()
                item["updated_at"] = _now()
                self._write(rows)
                self._log("start_agent", {"agent_id": agent_id})
                return item
            return None

    def stop_agent(self, agent_id: str, reason: str = "manual_stop") -> dict[str, Any] | None:
        with self._lock:
            rows = self._read()
            for item in rows:
                if item.get("agent_id") != agent_id:
                    continue
                item["status"] = "stopped"
                item["updated_at"] = _now()
                item["stop_reason"] = reason
                self._write(rows)
                self._log("stop_agent", {"agent_id": agent_id, "reason": reason})
                return item
            return None

    def heartbeat(self, agent_id: str) -> dict[str, Any] | None:
        with self._lock:
            rows = self._read()
            for item in rows:
                if item.get("agent_id") != agent_id:
                    continue
                item["heartbeat"] = _now()
                item["updated_at"] = _now()
                self._write(rows)
                return item
            return None

    def monitor_agents(self, stale_seconds: int = 120) -> list[dict[str, Any]]:
        now = datetime.now(timezone.utc)
        with self._lock:
            rows = self._read()
            monitored: list[dict[str, Any]] = []
            changed = False

            for item in rows:
                status = str(item.get("status", "unknown"))
                hb_text = str(item.get("heartbeat", ""))
                stale = False
                if status == "running" and hb_text:
                    try:
                        hb = datetime.fromisoformat(hb_text)
                        stale = (now - hb).total_seconds() > stale_seconds
                    except Exception:
                        stale = True
                elif status == "running" and not hb_text:
                    stale = True

                if stale:
                    item["status"] = "degraded"
                    item["updated_at"] = _now()
                    changed = True

                monitored.append(item)

            if changed:
                self._write(rows)
                self._log("monitor_agents", {"changed": True})

            return monitored

    def list_agents(self) -> list[dict[str, Any]]:
        with self._lock:
            return self._read()
