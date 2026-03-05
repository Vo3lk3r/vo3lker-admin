from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


class AgentCoordinator:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.base = self.root / "01_CORE" / "agent_brain" / "agent_coordination"
        self.file = self.base / "coordination.json"
        self.log_file = self.root / "01_CORE" / "agent_brain" / "brain_logs" / "agent_brain.log"
        self.base.mkdir(parents=True, exist_ok=True)
        if not self.file.exists():
            self.file.write_text(json.dumps({"agents": [], "assignments": []}, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    def _now(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def _read(self) -> dict[str, Any]:
        try:
            data = json.loads(self.file.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {"agents": [], "assignments": []}
        except Exception:
            return {"agents": [], "assignments": []}

    def _write(self, payload: dict[str, Any]) -> None:
        self.file.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    def _log(self, action: str, payload: dict[str, Any]) -> None:
        row = {"timestamp": self._now(), "engine": "coordination", "action": action, **payload}
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")

    def register_agent(self, agent_id: str, role: str) -> dict[str, Any]:
        payload = self._read()
        agents = payload.get("agents", [])
        if not isinstance(agents, list):
            agents = []
        row = {"agent_id": agent_id, "role": role, "status": "ready", "updated_at": self._now()}
        agents = [x for x in agents if not (isinstance(x, dict) and x.get("agent_id") == agent_id)]
        agents.append(row)
        payload["agents"] = agents
        self._write(payload)
        self._log("register_agent", {"agent_id": agent_id, "role": role})
        return row

    def assign_task(self, task_id: str, candidate_agents: list[str]) -> dict[str, Any] | None:
        payload = self._read()
        agents = [x for x in payload.get("agents", []) if isinstance(x, dict)]
        ready = [a for a in agents if a.get("status") == "ready" and a.get("agent_id") in candidate_agents]
        if not ready:
            return None
        selected = ready[0]
        assignment = {
            "assignment_id": f"asn_{uuid.uuid4().hex[:10]}",
            "task_id": task_id,
            "agent_id": selected.get("agent_id"),
            "status": "assigned",
            "created_at": self._now(),
        }
        assignments = payload.get("assignments", [])
        if not isinstance(assignments, list):
            assignments = []
        assignments.append(assignment)
        payload["assignments"] = assignments
        self._write(payload)
        self._log("assign_task", {"task_id": task_id, "agent_id": selected.get("agent_id")})
        return assignment

    def snapshot(self) -> dict[str, Any]:
        return self._read()
