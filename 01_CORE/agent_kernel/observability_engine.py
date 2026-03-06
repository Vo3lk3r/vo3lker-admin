from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

try:
    from .root_config import ROOT
except ImportError:
    from root_config import ROOT


class ObservabilityEngine:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.kernel_dir = self.root / "01_CORE" / "agent_kernel"
        self.log_file = self.kernel_dir / "agent_kernel.log"
        self.events_file = self.kernel_dir / "logs" / "events.jsonl"
        self.events_file.parent.mkdir(parents=True, exist_ok=True)
        if not self.log_file.exists():
            self.log_file.write_text("", encoding="utf-8")
        if not self.events_file.exists():
            self.events_file.write_text("", encoding="utf-8")

    def log(self, agent: str, action: str, tool: str, status: str, extra: dict[str, Any] | None = None) -> dict[str, Any]:
        row = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "agent": agent,
            "action": action,
            "tool": tool,
            "status": status,
            "extra": extra or {},
        }
        line = json.dumps(row, ensure_ascii=True)
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
        with self.events_file.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
        return row

    def recent(self, limit: int = 100) -> list[dict[str, Any]]:
        try:
            lines = self.events_file.read_text(encoding="utf-8").splitlines()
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
