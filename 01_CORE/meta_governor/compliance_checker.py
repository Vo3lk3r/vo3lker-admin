from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


class ComplianceChecker:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.base = self.root / "01_CORE" / "meta_governor" / "compliance"
        self.file = self.base / "compliance_checks.json"
        self.log_file = self.root / "01_CORE" / "meta_governor" / "meta_governor.log"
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
        row = {"timestamp": self._now(), "engine": "compliance", "action": action, **payload}
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")

    def check(self, task: dict[str, Any]) -> dict[str, Any]:
        tool = str(task.get("tool", ""))
        args = task.get("args", {}) if isinstance(task.get("args"), dict) else {}
        violations: list[str] = []

        for key in ("path", "file", "filepath", "target_path"):
            value = args.get(key)
            if value is None:
                continue
            path = Path(str(value))
            try:
                resolved = path.resolve()
                if resolved != self.root and self.root not in resolved.parents:
                    violations.append("path_outside_sandbox")
            except Exception:
                violations.append("invalid_path")

        if "secret" in json.dumps(args, ensure_ascii=True).lower():
            violations.append("potential_secret_handling")

        status = "pass" if not violations else "warn"
        row = {
            "timestamp": self._now(),
            "task_id": str(task.get("task_id", "")),
            "tool": tool,
            "status": status,
            "violations": violations,
        }

        rows = self._read()
        rows.append(row)
        self._write(rows)
        self._log("check", {"task_id": row["task_id"], "status": status, "violations": len(violations)})
        return row
