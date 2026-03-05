from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class GoalAwareness:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.base = self.root / "01_CORE" / "system_consciousness" / "goal_awareness"
        self.file = self.base / "goals.json"
        self.log_file = self.root / "01_CORE" / "system_consciousness" / "consciousness.log"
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

    def _log(self, action: str, payload: dict[str, Any]) -> None:
        row = {"timestamp": _now(), "engine": "goal_awareness", "action": action, **payload}
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")

    def add_goal(self, title: str, description: str, target_metric: str = "", target_value: float = 0.0) -> dict[str, Any]:
        rows = self._read()
        goal = {
            "goal_id": f"sc_goal_{uuid.uuid4().hex[:10]}",
            "title": title,
            "description": description,
            "target_metric": target_metric,
            "target_value": float(target_value),
            "progress": 0.0,
            "status": "active",
            "created_at": _now(),
            "updated_at": _now(),
        }
        rows.append(goal)
        self._write(rows)
        self._log("add_goal", {"goal_id": goal["goal_id"], "title": title})
        return goal

    def update_progress(self, goal_id: str, progress: float, status: str = "") -> dict[str, Any] | None:
        rows = self._read()
        for row in rows:
            if row.get("goal_id") == goal_id:
                row["progress"] = max(0.0, min(100.0, float(progress)))
                if status:
                    row["status"] = status
                row["updated_at"] = _now()
                self._write(rows)
                self._log("update_progress", {"goal_id": goal_id, "progress": row["progress"], "status": row.get("status", "")})
                return row
        return None

    def track_progress(self) -> dict[str, Any]:
        rows = self._read()
        active = [x for x in rows if isinstance(x, dict) and x.get("status") == "active"]
        avg_progress = sum(float(x.get("progress", 0.0)) for x in active) / len(active) if active else 0.0
        summary = {"total_goals": len(rows), "active_goals": len(active), "average_progress": round(avg_progress, 3)}
        self._log("track_progress", summary)
        return summary
