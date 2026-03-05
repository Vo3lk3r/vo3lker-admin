from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()
CONTEXT_FILE = ROOT / "01_CORE" / "context" / "context_state.json"


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


class ContextManager:
    """Stores active system context for the brain loop."""

    def __init__(self, path: Path = CONTEXT_FILE) -> None:
        self.path = path

    def load(self) -> dict[str, Any]:
        if not self.path.exists():
            return self.default()
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            return self.default()

    def save(self, state: dict[str, Any]) -> None:
        payload = dict(state)
        payload["updated_at"] = _now()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(payload, ensure_ascii=True, indent=2), encoding="utf-8")

    def default(self) -> dict[str, Any]:
        return {
            "active_tasks": [],
            "environment": {
                "root": str(ROOT),
                "sandbox": "workspace-write",
                "network": "off_by_default",
            },
            "updated_at": _now(),
        }
