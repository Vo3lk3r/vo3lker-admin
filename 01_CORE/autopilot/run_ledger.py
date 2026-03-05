from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
LEDGER_ROOT = ROOT / "telemetry" / "logs"


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def ensure_run_paths(run_id: str, when: datetime | None = None) -> dict[str, Path]:
    when = when or now_utc()
    day_dir = LEDGER_ROOT / when.strftime("%Y%m%d")
    day_dir.mkdir(parents=True, exist_ok=True)
    return {
        "day_dir": day_dir,
        "json": day_dir / f"run_{run_id}_autopilot_cycle.json",
        "jsonl": day_dir / f"run_{run_id}_autopilot_cycle.jsonl",
    }


def append_event(path: Path, event: str, payload: dict[str, Any], when: datetime | None = None) -> None:
    when = when or now_utc()
    row = {
        "time": when.isoformat(),
        "event": event,
        "payload": payload,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def write_summary(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
