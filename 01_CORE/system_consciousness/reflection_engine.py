from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class ReflectionEngine:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.base = self.root / "01_CORE" / "system_consciousness" / "reflection_engine"
        self.file = self.base / "reflections.json"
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
        row = {"timestamp": _now(), "engine": "reflection", "action": action, **payload}
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")

    def analyze_decision(self, decision: dict[str, Any], outcome: dict[str, Any]) -> dict[str, Any]:
        errors: list[str] = []
        if not bool(outcome.get("ok", False)):
            errors.append(str(outcome.get("reason", "execution_failure")))
        if decision.get("tool") == "sandbox" and outcome.get("status") == "blocked":
            errors.append("Sandbox action blocked by policy; token or scope mismatch.")

        reflection = {
            "timestamp": _now(),
            "decision_id": str(decision.get("decision_id", "")),
            "agent": str(decision.get("agent", "")),
            "tool": str(decision.get("tool", "")),
            "errors": errors,
            "error_count": len(errors),
            "improvements": [
                "Add pre-check for policy constraints.",
                "Use smaller reversible steps.",
            ] if errors else ["Maintain current decision pattern with periodic validation."],
        }

        rows = self._read()
        rows.append(reflection)
        self._write(rows)
        self._log("analyze_decision", {"decision_id": reflection["decision_id"], "error_count": len(errors)})
        return reflection
