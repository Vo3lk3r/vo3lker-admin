from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from compliance_checker import ComplianceChecker
from risk_engine import RiskEngine
from trust_system import TrustSystem

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


class DecisionAuthority:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.base = self.root / "01_CORE" / "meta_governor" / "decision_authority"
        self.file = self.base / "decisions.json"
        self.log_file = self.root / "01_CORE" / "meta_governor" / "meta_governor.log"
        self.risk = RiskEngine(self.root)
        self.trust = TrustSystem(self.root)
        self.compliance = ComplianceChecker(self.root)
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
        row = {"timestamp": self._now(), "engine": "decision_authority", "action": action, **payload}
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")

    def decide(self, agent_id: str, task: dict[str, Any]) -> dict[str, Any]:
        risk = self.risk.evaluate_task_risk(task)
        compliance = self.compliance.check(task)
        trust = self.trust.get_score(agent_id)

        decision = "allow"
        reason = "within_threshold"

        if compliance.get("status") == "warn":
            decision = "review"
            reason = "compliance_warning"

        if risk.get("risk_level") in {"high", "critical"}:
            decision = "review"
            reason = "high_risk"

        if float(trust.get("trust_score", 0.0)) < 0.3:
            decision = "escalate"
            reason = "low_trust"

        if risk.get("risk_level") == "critical" and compliance.get("status") == "warn":
            decision = "block"
            reason = "critical_risk_and_compliance_warning"

        row = {
            "timestamp": self._now(),
            "agent_id": agent_id,
            "task_id": str(task.get("task_id", "")),
            "decision": decision,
            "reason": reason,
            "risk": risk,
            "compliance": compliance,
            "trust_score": trust.get("trust_score", 0.0),
        }

        rows = self._read()
        rows.append(row)
        self._write(rows)
        self._log("decide", {"agent_id": agent_id, "task_id": row["task_id"], "decision": decision, "reason": reason})
        return row
