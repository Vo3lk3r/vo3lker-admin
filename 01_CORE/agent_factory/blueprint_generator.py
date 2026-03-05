from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, asdict


def _slugify(value: str) -> str:
  slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", value.strip().lower())
  return slug.strip("_") or "agent"


@dataclass
class AgentBlueprint:
  agent_id: str
  name: str
  role: str
  goals: list[str]
  created_at: str
  version: int

  def to_dict(self) -> dict:
    return asdict(self)


def generate_blueprint(name: str, role: str, goals: list[str] | None = None) -> dict:
  now = dt.datetime.now(dt.UTC).strftime("%Y%m%d_%H%M%S")
  safe_name = _slugify(name)
  blueprint = AgentBlueprint(
    agent_id=f"{safe_name}_{now}",
    name=safe_name,
    role=role.strip() or "generalist",
    goals=goals or ["execute assigned tasks safely", "report clear status"],
    created_at=dt.datetime.now(dt.UTC).isoformat(),
    version=1,
  )
  return blueprint.to_dict()
