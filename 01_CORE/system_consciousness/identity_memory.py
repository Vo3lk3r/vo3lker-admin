from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class IdentityMemory:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.base = self.root / "01_CORE" / "system_consciousness" / "identity_memory"
        self.file = self.base / "identity.json"
        self.log_file = self.root / "01_CORE" / "system_consciousness" / "consciousness.log"
        self.base.mkdir(parents=True, exist_ok=True)
        if not self.file.exists():
            self.file.write_text(
                json.dumps(
                    {
                        "mission": "",
                        "long_term_goals": [],
                        "principles": ["safety_first", "reversibility", "traceability"],
                        "updated_at": "",
                    },
                    ensure_ascii=True,
                    indent=2,
                ) + "\n",
                encoding="utf-8",
            )

    def _read(self) -> dict[str, Any]:
        try:
            data = json.loads(self.file.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _write(self, data: dict[str, Any]) -> None:
        data["updated_at"] = _now()
        self.file.write_text(json.dumps(data, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    def _log(self, action: str, payload: dict[str, Any]) -> None:
        row = {"timestamp": _now(), "engine": "identity_memory", "action": action, **payload}
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")

    def set_mission(self, mission: str) -> dict[str, Any]:
        data = self._read()
        data["mission"] = mission
        self._write(data)
        self._log("set_mission", {"length": len(mission)})
        return data

    def add_long_term_goal(self, goal: str) -> dict[str, Any]:
        data = self._read()
        goals = data.get("long_term_goals", [])
        if not isinstance(goals, list):
            goals = []
        if goal not in goals:
            goals.append(goal)
        data["long_term_goals"] = goals
        self._write(data)
        self._log("add_long_term_goal", {"goal": goal[:120]})
        return data

    def snapshot(self) -> dict[str, Any]:
        return self._read()
