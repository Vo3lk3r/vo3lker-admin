from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class ReasoningEngine:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.base = self.root / "01_CORE" / "agent_brain" / "reasoning_engine"
        self.file = self.base / "reasoning_history.json"
        self.log_file = self.root / "01_CORE" / "agent_brain" / "brain_logs" / "agent_brain.log"
        self.base.mkdir(parents=True, exist_ok=True)
        if not self.file.exists():
            self.file.write_text("[]\n", encoding="utf-8")

    def _read(self) -> list[dict[str, Any]]:
        try:
            rows = json.loads(self.file.read_text(encoding="utf-8"))
            return rows if isinstance(rows, list) else []
        except Exception:
            return []

    def _write(self, rows: list[dict[str, Any]]) -> None:
        self.file.write_text(json.dumps(rows, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    def _log(self, action: str, payload: dict[str, Any]) -> None:
        row = {"timestamp": _now(), "engine": "reasoning", "action": action, **payload}
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")

    def analyze_problem(self, problem: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        context = context or {}
        findings: list[str] = []
        risks: list[str] = []
        assumptions: list[str] = []

        p = problem.lower()
        if "failed" in p or "error" in p:
            findings.append("Problem includes explicit failure indicators.")
            risks.append("Execution might regress without rollback safeguards.")
        if "network" in p:
            findings.append("Network dependency detected.")
            risks.append("Offline environments may block progress.")
        if not findings:
            findings.append("No obvious failure token found; proceed with incremental validation.")
        assumptions.append("Workspace paths remain within sandbox root.")

        result = {
            "timestamp": _now(),
            "problem": problem,
            "context": context,
            "findings": findings,
            "risks": risks,
            "assumptions": assumptions,
            "recommended_mode": "safe_incremental",
        }

        rows = self._read()
        rows.append(result)
        self._write(rows)
        self._log("analyze_problem", {"problem": problem[:120], "risks": len(risks)})
        return result
