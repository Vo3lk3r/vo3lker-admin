from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


class InterventionEngine:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.base = self.root / "01_CORE" / "meta_governor" / "intervention"
        self.file = self.base / "interventions.json"
        self.log_file = self.root / "01_CORE" / "meta_governor" / "meta_governor.log"
        self.base.mkdir(parents=True, exist_ok=True)
        if not self.file.exists():
            self.file.write_text("[]\n", encoding="utf-8")

    def _now(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def _read(self) -> list[dict[str, Any]]:
        try:
            rows = json.loads(self.file.read_text(encoding="utf-8"))
            return rows if isinstance(rows, list) else []
        except Exception:
            return []

    def _write(self, rows: list[dict[str, Any]]) -> None:
        self.file.write_text(json.dumps(rows, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    def _log(self, action: str, payload: dict[str, Any]) -> None:
        row = {"timestamp": self._now(), "engine": "intervention", "action": action, **payload}
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")

    def stop_agent(self, agent_id: str, reason: str) -> dict[str, Any]:
        row = {"timestamp": self._now(), "type": "stop_agent", "agent_id": agent_id, "reason": reason}
        rows = self._read()
        rows.append(row)
        self._write(rows)
        self._log("stop_agent", {"agent_id": agent_id, "reason": reason})
        return row

    def modify_task(self, task_id: str, patch: dict[str, Any], reason: str) -> dict[str, Any]:
        row = {"timestamp": self._now(), "type": "modify_task", "task_id": task_id, "patch": patch, "reason": reason}
        rows = self._read()
        rows.append(row)
        self._write(rows)
        self._log("modify_task", {"task_id": task_id, "reason": reason})
        return row

    def redirect_action(self, task_id: str, target_tool: str, reason: str) -> dict[str, Any]:
        row = {"timestamp": self._now(), "type": "redirect_action", "task_id": task_id, "target_tool": target_tool, "reason": reason}
        rows = self._read()
        rows.append(row)
        self._write(rows)
        self._log("redirect_action", {"task_id": task_id, "target_tool": target_tool, "reason": reason})
        return row
