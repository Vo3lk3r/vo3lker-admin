from __future__ import annotations

from dataclasses import dataclass
from threading import RLock


@dataclass(slots=True)
class PriorityRule:
  domain: str
  weight: float


class PriorityManager:
  def __init__(self) -> None:
    self._lock = RLock()
    self._rules: dict[str, PriorityRule] = {}

  def set_priorities(self, rules: list[PriorityRule]) -> list[PriorityRule]:
    with self._lock:
      for rule in rules:
        self._rules[rule.domain] = rule
      return list(self._rules.values())

  def score(self, domain: str, base: float) -> float:
    with self._lock:
      weight = self._rules.get(domain, PriorityRule(domain=domain, weight=1.0)).weight
    return round(float(base) * float(weight), 6)
