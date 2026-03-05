from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any
from uuid import uuid4


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class Experience:
  experience_id: str
  agent_id: str
  task_type: str
  outcome: str
  summary: str
  metrics: dict[str, Any] = field(default_factory=dict)
  tags: set[str] = field(default_factory=set)
  created_at: str = field(default_factory=_utc_now_iso)


class LearningEngine:
  def __init__(self) -> None:
    self._lock = RLock()
    self._experiences: list[Experience] = []

  def store_experience(
    self,
    agent_id: str,
    task_type: str,
    outcome: str,
    summary: str,
    metrics: dict[str, Any] | None = None,
    tags: set[str] | None = None,
  ) -> Experience:
    if not all([agent_id.strip(), task_type.strip(), outcome.strip(), summary.strip()]):
      raise ValueError("Agent id, task type, outcome, and summary are required.")
    exp = Experience(
      experience_id=f"exp-{uuid4()}",
      agent_id=agent_id.strip(),
      task_type=task_type.strip(),
      outcome=outcome.strip(),
      summary=summary.strip(),
      metrics=dict(metrics or {}),
      tags=set(tags or set()),
    )
    with self._lock:
      self._experiences.append(exp)
    return exp

  def get_experiences_for_agent(self, agent_id: str) -> list[Experience]:
    with self._lock:
      return [x for x in self._experiences if x.agent_id == agent_id]

  def query_by_tag(self, tag: str) -> list[Experience]:
    with self._lock:
      return [x for x in self._experiences if tag in x.tags]

  def strategy_recommendations(self, task_type: str) -> list[str]:
    with self._lock:
      relevant = [x for x in self._experiences if x.task_type == task_type]
    if not relevant:
      return []

    score_counter: Counter[str] = Counter()
    for exp in relevant:
      strategy = str(exp.metrics.get("strategy", "default"))
      if exp.outcome.lower() in {"success", "completed"}:
        score_counter[strategy] += 2
      elif exp.outcome.lower() in {"partial"}:
        score_counter[strategy] += 1
      else:
        score_counter[strategy] -= 1
    return [name for name, _score in score_counter.most_common(3)]
