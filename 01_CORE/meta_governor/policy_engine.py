from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class PolicyEngine:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.base = self.root / "01_CORE" / "meta_governor" / "policy"
        self.file = self.base / "policies.json"
        self.log_file = self.root / "01_CORE" / "meta_governor" / "meta_governor.log"
        self.base.mkdir(parents=True, exist_ok=True)
        if not self.file.exists():
            self.file.write_text(
                json.dumps(
                    {
                        "rules": [
                            {"rule_id": "rule_sandbox_root", "type": "path", "condition": "inside_workspace_root", "action": "require"},
                            {"rule_id": "rule_no_secrets", "type": "data", "condition": "no_secret_patterns", "action": "require"},
                            {"rule_id": "rule_no_destructive", "type": "command", "condition": "no_dangerous_commands", "action": "require_or_approve"},
                        ],
                        "updated_at": _now(),
                    },
                    ensure_ascii=True,
                    indent=2,
                ) + "\n",
                encoding="utf-8",
            )

    def _read(self) -> dict[str, Any]:
        try:
            data = json.loads(self.file.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {"rules": [], "updated_at": ""}
        except Exception:
            return {"rules": [], "updated_at": ""}

    def _write(self, data: dict[str, Any]) -> None:
        data["updated_at"] = _now()
        self.file.write_text(json.dumps(data, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    def _log(self, action: str, payload: dict[str, Any]) -> None:
        row = {"timestamp": _now(), "engine": "policy", "action": action, **payload}
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")

    def define_rule(self, rule_type: str, condition: str, action: str) -> dict[str, Any]:
        data = self._read()
        rules = data.get("rules", [])
        if not isinstance(rules, list):
            rules = []
        row = {
            "rule_id": f"rule_{uuid.uuid4().hex[:10]}",
            "type": rule_type,
            "condition": condition,
            "action": action,
            "created_at": _now(),
        }
        rules.append(row)
        data["rules"] = rules
        self._write(data)
        self._log("define_rule", {"rule_id": row["rule_id"], "type": rule_type})
        return row

    def list_rules(self) -> list[dict[str, Any]]:
        data = self._read()
        rules = data.get("rules", [])
        return rules if isinstance(rules, list) else []
