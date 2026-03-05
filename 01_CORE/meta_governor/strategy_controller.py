from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


class StrategyController:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.base = self.root / "01_CORE" / "meta_governor" / "strategy"
        self.file = self.base / "strategy_state.json"
        self.log_file = self.root / "01_CORE" / "meta_governor" / "meta_governor.log"
        self.base.mkdir(parents=True, exist_ok=True)
        if not self.file.exists():
            self.file.write_text(
                json.dumps(
                    {
                        "system_goals": ["reliability", "safety", "traceability"],
                        "current_strategy": "stable_incremental",
                        "last_adjustment": "",
                    },
                    ensure_ascii=True,
                    indent=2,
                ) + "\n",
                encoding="utf-8",
            )

    def _now(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def _read(self) -> dict[str, Any]:
        try:
            data = json.loads(self.file.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _write(self, data: dict[str, Any]) -> None:
        data["last_adjustment"] = self._now()
        self.file.write_text(json.dumps(data, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    def _log(self, action: str, payload: dict[str, Any]) -> None:
        row = {"timestamp": self._now(), "engine": "strategy", "action": action, **payload}
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")

    def adjust_system_goals(self, goals: list[str], strategy: str) -> dict[str, Any]:
        data = self._read()
        data["system_goals"] = [str(x) for x in goals]
        data["current_strategy"] = strategy
        self._write(data)
        self._log("adjust_system_goals", {"strategy": strategy, "goals_count": len(goals)})
        return data

    def snapshot(self) -> dict[str, Any]:
        return self._read()
