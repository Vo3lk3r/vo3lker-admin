from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class TelemetryEngine:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.telemetry_dir = self.root / "01_CORE" / "mcp_supernode" / "telemetry"
        self.logs_dir = self.root / "01_CORE" / "mcp_supernode" / "logs"
        self.telemetry_file = self.telemetry_dir / "events.jsonl"
        self.gateway_log_file = self.logs_dir / "gateway.log"

        self.telemetry_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        if not self.telemetry_file.exists():
            self.telemetry_file.write_text("", encoding="utf-8")
        if not self.gateway_log_file.exists():
            self.gateway_log_file.write_text("", encoding="utf-8")

    def log(self, tool: str, server: str, latency_ms: float, status: str, agent: str = "") -> dict[str, Any]:
        row = {
            "timestamp": _now(),
            "agent": agent,
            "tool": tool,
            "server": server,
            "latency": round(float(latency_ms), 3),
            "status": status,
        }

        line = json.dumps(row, ensure_ascii=True)
        with self.telemetry_file.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
        with self.gateway_log_file.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
        return row

    def recent(self, limit: int = 200) -> list[dict[str, Any]]:
        try:
            lines = self.telemetry_file.read_text(encoding="utf-8").splitlines()
        except Exception:
            return []

        rows: list[dict[str, Any]] = []
        for line in lines[-limit:]:
            try:
                data = json.loads(line)
                if isinstance(data, dict):
                    rows.append(data)
            except Exception:
                continue
        return rows
