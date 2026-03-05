from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()

DANGEROUS_TOKENS = ["rm -rf", "del /f", "format", "shutdown", "reg delete", "invoke-expression", "powershell -enc", "cmd /c"]
SECRET_TOKENS = ["api_key", "token", "password", "secret", "authorization", "id_rsa", ".pem", ".env"]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class RiskEngine:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.base = self.root / "01_CORE" / "meta_governor" / "risk_engine"
        self.file = self.base / "risk_history.json"
        self.log_file = self.root / "01_CORE" / "meta_governor" / "meta_governor.log"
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
        row = {"timestamp": _now(), "engine": "risk", "action": action, **payload}
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")

    def evaluate_task_risk(self, task: dict[str, Any]) -> dict[str, Any]:
        risk_score = 0.0
        reasons: list[str] = []

        tool = str(task.get("tool", ""))
        args = task.get("args", {}) if isinstance(task.get("args"), dict) else {}
        text = f"{tool} {json.dumps(args, ensure_ascii=True)}".lower()

        if any(token in text for token in DANGEROUS_TOKENS):
            risk_score += 0.7
            reasons.append("dangerous_token_detected")
        if any(token in text for token in SECRET_TOKENS):
            risk_score += 0.5
            reasons.append("secret_token_detected")
        if tool in {"sandbox", "run_code"}:
            risk_score += 0.25
            reasons.append("high_power_tool")
        if str(task.get("approval_token", "")):
            risk_score -= 0.1

        risk_score = max(0.0, min(1.0, risk_score))
        level = "low"
        if risk_score >= 0.75:
            level = "critical"
        elif risk_score >= 0.5:
            level = "high"
        elif risk_score >= 0.25:
            level = "medium"

        row = {
            "timestamp": _now(),
            "task_id": str(task.get("task_id", "")),
            "tool": tool,
            "risk_score": round(risk_score, 3),
            "risk_level": level,
            "reasons": reasons,
        }

        rows = self._read()
        rows.append(row)
        self._write(rows)
        self._log("evaluate_task_risk", {"task_id": row["task_id"], "risk_level": level, "risk_score": row["risk_score"]})
        return row
