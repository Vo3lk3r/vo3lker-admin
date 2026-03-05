from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class GoalEngine:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.base = self.root / "01_CORE" / "agent_brain" / "goal_engine"
        self.store = self.base / "goals.json"
        self.log_file = self.root / "01_CORE" / "agent_brain" / "brain_logs" / "agent_brain.log"
        self.base.mkdir(parents=True, exist_ok=True)
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        if not self.store.exists():
            self.store.write_text("[]\n", encoding="utf-8")
        if not self.log_file.exists():
            self.log_file.write_text("", encoding="utf-8")

    def _read(self) -> list[dict[str, Any]]:
        try:
            payload = json.loads(self.store.read_text(encoding="utf-8"))
            return payload if isinstance(payload, list) else []
        except Exception:
            return []

    def _write(self, rows: list[dict[str, Any]]) -> None:
        self.store.write_text(json.dumps(rows, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    def _log(self, action: str, payload: dict[str, Any]) -> None:
        row = {"timestamp": _now(), "engine": "goal", "action": action, **payload}
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")

    def define_goal(self, title: str, description: str, priority: int = 3, owner_agent: str = "") -> dict[str, Any]:
        rows = self._read()
        goal = {
            "goal_id": f"goal_{uuid.uuid4().hex[:10]}",
            "title": title,
            "description": description,
            "priority": max(1, min(5, int(priority))),
            "owner_agent": owner_agent,
            "status": "active",
            "created_at": _now(),
            "updated_at": _now(),
        }
        rows.append(goal)
        self._write(rows)
        self._log("define_goal", {"goal_id": goal["goal_id"], "title": title})
        return goal

    def set_status(self, goal_id: str, status: str) -> dict[str, Any] | None:
        rows = self._read()
        for row in rows:
            if row.get("goal_id") == goal_id:
                row["status"] = status
                row["updated_at"] = _now()
                self._write(rows)
                self._log("set_status", {"goal_id": goal_id, "status": status})
                return row
        return None

    def list_goals(self, status: str = "") -> list[dict[str, Any]]:
        rows = self._read()
        if status:
            rows = [x for x in rows if x.get("status") == status]
        return sorted(rows, key=lambda x: (int(x.get("priority", 5)), str(x.get("created_at", ""))))

    def next_goal(self) -> dict[str, Any] | None:
        active = self.list_goals(status="active")
        return active[0] if active else None
