from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class MetaDecisionEngine:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.base = self.root / "01_CORE" / "system_consciousness" / "meta_decision"
        self.file = self.base / "decisions.json"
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
        row = {"timestamp": _now(), "engine": "meta_decision", "action": action, **payload}
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")

    def decide(self, observation: dict[str, Any], goal_summary: dict[str, Any], strategy_review: dict[str, Any], reflection: dict[str, Any]) -> dict[str, Any]:
        queued = int(observation.get("tasks", {}).get("queued", 0)) if isinstance(observation.get("tasks"), dict) else 0
        failed = int(observation.get("tasks", {}).get("failed", 0)) if isinstance(observation.get("tasks"), dict) else 0
        inefficiencies = len(strategy_review.get("inefficiencies", [])) if isinstance(strategy_review, dict) else 0
        errors = int(reflection.get("error_count", 0)) if isinstance(reflection, dict) else 0

        decision = "continue"
        reason = "System operating within normal thresholds."

        if failed > 3 or errors > 2:
            decision = "pause"
            reason = "High failure/error rate detected."
        elif inefficiencies > 0:
            decision = "adapt"
            reason = "Inefficiencies detected; strategy adaptation required."
        elif queued == 0 and int(goal_summary.get("active_goals", 0)) == 0:
            decision = "stop"
            reason = "No queued tasks and no active goals."

        row = {
            "timestamp": _now(),
            "decision": decision,
            "reason": reason,
            "signals": {
                "queued": queued,
                "failed": failed,
                "inefficiencies": inefficiencies,
                "errors": errors,
            },
        }

        rows = self._read()
        rows.append(row)
        self._write(rows)
        self._log("decide", {"decision": decision, "reason": reason})
        return row
