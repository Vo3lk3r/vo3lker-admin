from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class StrategyMonitor:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.base = self.root / "01_CORE" / "system_consciousness" / "strategy_monitor"
        self.file = self.base / "strategy_reviews.json"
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
        row = {"timestamp": _now(), "engine": "strategy_monitor", "action": action, **payload}
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")

    def evaluate_plan(self, plan: dict[str, Any], metrics: dict[str, Any] | None = None) -> dict[str, Any]:
        metrics = metrics or {}
        steps = plan.get("steps", []) if isinstance(plan, dict) else []
        if not isinstance(steps, list):
            steps = []

        done = len([s for s in steps if isinstance(s, dict) and s.get("status") == "done"])
        total = len(steps)
        completion = (done / total * 100.0) if total else 0.0

        inefficiencies: list[str] = []
        if metrics.get("retry_rate", 0) > 0.2:
            inefficiencies.append("High retry rate detected.")
        if metrics.get("avg_step_latency_ms", 0) > 5000:
            inefficiencies.append("Step latency exceeds threshold.")
        if total > 0 and completion < 25.0:
            inefficiencies.append("Plan completion is low for current step count.")

        review = {
            "timestamp": _now(),
            "plan_id": str(plan.get("plan_id", "")),
            "completion_percent": round(completion, 3),
            "inefficiencies": inefficiencies,
            "metrics": metrics,
            "recommendation": "optimize" if inefficiencies else "continue",
        }

        rows = self._read()
        rows.append(review)
        self._write(rows)
        self._log("evaluate_plan", {"plan_id": review["plan_id"], "inefficiencies": len(inefficiencies)})
        return review
