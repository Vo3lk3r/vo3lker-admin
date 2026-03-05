from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class AutonomyState:
  level: float = 0.5
  emergency_shutdown: bool = False


class AutonomyController:
  def __init__(self) -> None:
    self._state = AutonomyState()

  def control_autonomy_levels(self, level: float) -> AutonomyState:
    self._state.level = max(0.0, min(1.0, float(level)))
    return AutonomyState(level=self._state.level, emergency_shutdown=self._state.emergency_shutdown)

  def enable_emergency_shutdown(self, enabled: bool = True) -> AutonomyState:
    self._state.emergency_shutdown = bool(enabled)
    return AutonomyState(level=self._state.level, emergency_shutdown=self._state.emergency_shutdown)

  def state(self) -> AutonomyState:
    return AutonomyState(level=self._state.level, emergency_shutdown=self._state.emergency_shutdown)
