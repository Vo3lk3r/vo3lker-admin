from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class TrustSystem:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.base = self.root / "01_CORE" / "meta_governor" / "trust_system"
        self.file = self.base / "trust_scores.json"
        self.log_file = self.root / "01_CORE" / "meta_governor" / "meta_governor.log"
        self.base.mkdir(parents=True, exist_ok=True)
        if not self.file.exists():
            self.file.write_text("{}\n", encoding="utf-8")

    def _read(self) -> dict[str, Any]:
        try:
            data = json.loads(self.file.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _write(self, data: dict[str, Any]) -> None:
        self.file.write_text(json.dumps(data, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    def _log(self, action: str, payload: dict[str, Any]) -> None:
        row = {"timestamp": _now(), "engine": "trust", "action": action, **payload}
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")

    def score_agent(self, agent_id: str, success: bool, policy_violation: bool = False) -> dict[str, Any]:
        data = self._read()
        row = data.get(agent_id, {"trust_score": 0.7, "successful_runs": 0, "failed_runs": 0, "policy_violations": 0, "updated_at": ""})

        if success:
            row["successful_runs"] = int(row.get("successful_runs", 0)) + 1
            row["trust_score"] = min(1.0, float(row.get("trust_score", 0.7)) + 0.03)
        else:
            row["failed_runs"] = int(row.get("failed_runs", 0)) + 1
            row["trust_score"] = max(0.0, float(row.get("trust_score", 0.7)) - 0.05)

        if policy_violation:
            row["policy_violations"] = int(row.get("policy_violations", 0)) + 1
            row["trust_score"] = max(0.0, float(row.get("trust_score", 0.7)) - 0.1)

        row["trust_score"] = round(float(row.get("trust_score", 0.0)), 3)
        row["updated_at"] = _now()
        data[agent_id] = row
        self._write(data)
        self._log("score_agent", {"agent_id": agent_id, "trust_score": row["trust_score"]})
        return row

    def get_score(self, agent_id: str) -> dict[str, Any]:
        data = self._read()
        return data.get(agent_id, {"trust_score": 0.0, "successful_runs": 0, "failed_runs": 0, "policy_violations": 0, "updated_at": ""})
