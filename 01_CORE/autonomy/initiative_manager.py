from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class Initiative:
  initiative_id: str
  goal_id: str
  strategy_id: str
  workflow: list[str] = field(default_factory=list)
  status: str = "launched"
  launched_at: str = field(default_factory=_utc_now_iso)
  metadata: dict[str, Any] = field(default_factory=dict)


class InitiativeManager:
  def launch_workflows(self, goal_id: str, strategy_id: str, steps: list[str], metadata: dict[str, Any] | None = None) -> Initiative:
    return Initiative(
      initiative_id=f"init-{uuid4()}",
      goal_id=goal_id,
      strategy_id=strategy_id,
      workflow=list(steps),
      metadata=dict(metadata or {}),
    )
