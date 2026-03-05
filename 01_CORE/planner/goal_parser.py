from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class ParsedGoal:
  title: str
  objective: str
  constraints: list[str] = field(default_factory=list)
  priorities: list[str] = field(default_factory=list)
  metadata: dict[str, Any] = field(default_factory=dict)


class GoalParser:
  def parse_goal(self, raw_goal: str, metadata: dict[str, Any] | None = None) -> ParsedGoal:
    text = str(raw_goal or "").strip()
    if not text:
      raise ValueError("Goal text is required.")

    lines = [x.strip() for x in text.splitlines() if x.strip()]
    title = lines[0] if lines else text
    objective = text
    constraints = [x.split(":", 1)[1].strip() for x in lines if x.lower().startswith("constraint:")]
    priorities = [x.split(":", 1)[1].strip() for x in lines if x.lower().startswith("priority:")]
    return ParsedGoal(
      title=title,
      objective=objective,
      constraints=constraints,
      priorities=priorities,
      metadata=dict(metadata or {}),
    )
