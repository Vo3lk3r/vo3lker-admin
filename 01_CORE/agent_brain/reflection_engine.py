from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


class ReflectionEngine:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.base = self.root / "01_CORE" / "agent_brain" / "reflection_engine"
        self.file = self.base / "reflections.json"
        self.log_file = self.root / "01_CORE" / "agent_brain" / "brain_logs" / "agent_brain.log"
        self.base.mkdir(parents=True, exist_ok=True)
        if not self.file.exists():
            self.file.write_text("[]\n", encoding="utf-8")

    def _now(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def _read(self) -> list[dict[str, Any]]:
        try:
            data = json.loads(self.file.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def _write(self, rows: list[dict[str, Any]]) -> None:
        self.file.write_text(json.dumps(rows, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    def _log(self, action: str, payload: dict[str, Any]) -> None:
        row = {"timestamp": self._now(), "engine": "reflection", "action": action, **payload}
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")

    def reflect(self, plan: dict[str, Any], outcome: dict[str, Any], reasoning: dict[str, Any] | None = None) -> dict[str, Any]:
        ok = bool(outcome.get("ok", False))
        mistakes: list[str] = []
        improvements: list[str] = []

        if not ok:
            mistakes.append(str(outcome.get("reason", "execution_failed")))
            improvements.append("Add pre-execution validation and fallback path.")
        else:
            improvements.append("Preserve strategy and increase automation depth incrementally.")

        risks = []
        if isinstance(reasoning, dict):
            risks = [str(x) for x in reasoning.get("risks", []) if isinstance(x, str)]
            if risks:
                improvements.append("Address top risk before scaling execution.")

        reflection = {
            "timestamp": self._now(),
            "plan_id": str(plan.get("plan_id", "")),
            "outcome_ok": ok,
            "mistakes": mistakes,
            "improvements": list(dict.fromkeys(improvements)),
            "risk_context": risks,
        }

        rows = self._read()
        rows.append(reflection)
        self._write(rows)
        self._log("reflect", {"plan_id": reflection["plan_id"], "outcome_ok": ok})
        return reflection
