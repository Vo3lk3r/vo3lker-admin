from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class PolicyState:
  autonomy_level: float = 0.5
  max_parallel_initiatives: int = 3
  require_human_review_threshold: float = 0.85
  blocked: bool = False
  reasons: list[str] = field(default_factory=list)


class AutonomyPolicy:
  def __init__(self) -> None:
    self._state = PolicyState()

  def manage_autonomy_level(self, target_level: float) -> PolicyState:
    self._state.autonomy_level = max(0.0, min(1.0, target_level))
    return self._state

  def enforce(self, risk_score: float) -> PolicyState:
    self._state.reasons = []
    if risk_score >= self._state.require_human_review_threshold:
      self._state.blocked = True
      self._state.reasons.append("human_review_required")
    else:
      self._state.blocked = False
    return self._state

  def state(self) -> PolicyState:
    return self._state
