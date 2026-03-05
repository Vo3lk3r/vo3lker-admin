from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


class AuditEngine:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.base = self.root / "01_CORE" / "meta_governor" / "audit"
        self.file = self.base / "audit_trail.jsonl"
        self.log_file = self.root / "01_CORE" / "meta_governor" / "meta_governor.log"
        self.base.mkdir(parents=True, exist_ok=True)
        if not self.file.exists():
            self.file.write_text("", encoding="utf-8")

    def _now(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def _log_meta(self, action: str, payload: dict[str, Any]) -> None:
        row = {"timestamp": self._now(), "engine": "audit", "action": action, **payload}
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")

    def log_action(self, agent_id: str, action: str, tool: str, status: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        row = {
            "timestamp": self._now(),
            "agent_id": agent_id,
            "action": action,
            "tool": tool,
            "status": status,
            "payload": payload or {},
        }
        with self.file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")
        self._log_meta("log_action", {"agent_id": agent_id, "action": action, "status": status})
        return row

    def recent(self, limit: int = 200) -> list[dict[str, Any]]:
        try:
            lines = self.file.read_text(encoding="utf-8").splitlines()
        except Exception:
            return []
        out: list[dict[str, Any]] = []
        for line in lines[-limit:]:
            try:
                data = json.loads(line)
                if isinstance(data, dict):
                    out.append(data)
            except Exception:
                continue
        return out
