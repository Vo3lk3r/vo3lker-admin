from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class PlanningEngine:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.base = self.root / "01_CORE" / "agent_brain" / "planning_engine"
        self.store = self.base / "plans.json"
        self.log_file = self.root / "01_CORE" / "agent_brain" / "brain_logs" / "agent_brain.log"
        self.base.mkdir(parents=True, exist_ok=True)
        if not self.store.exists():
            self.store.write_text("[]\n", encoding="utf-8")

    def _read(self) -> list[dict[str, Any]]:
        try:
            rows = json.loads(self.store.read_text(encoding="utf-8"))
            return rows if isinstance(rows, list) else []
        except Exception:
            return []

    def _write(self, rows: list[dict[str, Any]]) -> None:
        self.store.write_text(json.dumps(rows, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    def _log(self, action: str, payload: dict[str, Any]) -> None:
        row = {"timestamp": _now(), "engine": "planning", "action": action, **payload}
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")

    def create_plan(self, goal: dict[str, Any], constraints: dict[str, Any] | None = None) -> dict[str, Any]:
        goal_id = str(goal.get("goal_id", ""))
        title = str(goal.get("title", "untitled_goal"))
        constraints = constraints or {}

        steps = [
            {"step_id": "s1", "title": f"Clarify scope for {title}", "status": "pending"},
            {"step_id": "s2", "title": "Select tools and resources", "status": "pending"},
            {"step_id": "s3", "title": "Execute core actions", "status": "pending"},
            {"step_id": "s4", "title": "Validate outputs and capture learnings", "status": "pending"},
        ]
        if constraints.get("no_network", False):
            steps.insert(1, {"step_id": "s1b", "title": "Apply offline execution strategy", "status": "pending"})

        plan = {
            "plan_id": f"plan_{uuid.uuid4().hex[:10]}",
            "goal_id": goal_id,
            "title": f"Plan for {title}",
            "constraints": constraints,
            "steps": steps,
            "status": "draft",
            "created_at": _now(),
            "updated_at": _now(),
        }

        rows = self._read()
        rows.append(plan)
        self._write(rows)
        self._log("create_plan", {"plan_id": plan["plan_id"], "goal_id": goal_id})
        return plan

    def update_step(self, plan_id: str, step_id: str, status: str) -> dict[str, Any] | None:
        rows = self._read()
        for plan in rows:
            if plan.get("plan_id") != plan_id:
                continue
            for step in plan.get("steps", []):
                if isinstance(step, dict) and step.get("step_id") == step_id:
                    step["status"] = status
                    plan["updated_at"] = _now()
                    self._write(rows)
                    self._log("update_step", {"plan_id": plan_id, "step_id": step_id, "status": status})
                    return plan
        return None

    def list_plans(self, goal_id: str = "") -> list[dict[str, Any]]:
        rows = self._read()
        if goal_id:
            rows = [x for x in rows if x.get("goal_id") == goal_id]
        return rows
