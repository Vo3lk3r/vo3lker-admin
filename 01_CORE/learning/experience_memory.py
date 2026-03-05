from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any
from uuid import uuid4


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class ExperienceRecord:
  experience_id: str
  task_id: str
  agent_id: str
  outcome: str
  reward_units: int
  notes: str = ""
  metadata: dict[str, Any] = field(default_factory=dict)
  created_at: str = field(default_factory=_utc_now_iso)


class ExperienceMemory:
  def __init__(self, db_path: str | Path) -> None:
    self._lock = RLock()
    self._db_path = Path(db_path)
    self._db_path.parent.mkdir(parents=True, exist_ok=True)
    if not self._db_path.exists():
      self._write({"experiences": []})

  def store_experience(
    self,
    task_id: str,
    agent_id: str,
    outcome: str,
    reward_units: int,
    notes: str = "",
    metadata: dict[str, Any] | None = None,
  ) -> ExperienceRecord:
    row = ExperienceRecord(
      experience_id=f"exp-{uuid4()}",
      task_id=task_id,
      agent_id=agent_id,
      outcome=outcome,
      reward_units=reward_units,
      notes=notes,
      metadata=dict(metadata or {}),
    )
    with self._lock:
      data = self._read()
      data.setdefault("experiences", []).append(self._to_dict(row))
      self._write(data)
      return row

  def list_experience(self, limit: int = 100) -> list[ExperienceRecord]:
    with self._lock:
      rows = self._read().get("experiences", [])
      return [self._from_dict(x) for x in rows[-limit:]]

  def _read(self) -> dict[str, Any]:
    try:
      data = json.loads(self._db_path.read_text(encoding="utf-8"))
      if isinstance(data, dict):
        data.setdefault("experiences", [])
        return data
      return {"experiences": []}
    except json.JSONDecodeError:
      return {"experiences": []}

  def _write(self, payload: dict[str, Any]) -> None:
    self._db_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

  def _to_dict(self, row: ExperienceRecord) -> dict[str, Any]:
    return {
      "experience_id": row.experience_id,
      "task_id": row.task_id,
      "agent_id": row.agent_id,
      "outcome": row.outcome,
      "reward_units": row.reward_units,
      "notes": row.notes,
      "metadata": row.metadata,
      "created_at": row.created_at,
    }

  def _from_dict(self, row: dict[str, Any]) -> ExperienceRecord:
    return ExperienceRecord(
      experience_id=str(row.get("experience_id", "")),
      task_id=str(row.get("task_id", "")),
      agent_id=str(row.get("agent_id", "")),
      outcome=str(row.get("outcome", "")),
      reward_units=int(row.get("reward_units", 0)),
      notes=str(row.get("notes", "")),
      metadata=dict(row.get("metadata", {})),
      created_at=str(row.get("created_at", _utc_now_iso())),
    )
