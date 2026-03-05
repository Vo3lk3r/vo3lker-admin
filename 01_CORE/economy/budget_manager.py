from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class BudgetState:
  total_budget: float
  reserved_budget: float = 0.0
  spent_budget: float = 0.0

  @property
  def available_budget(self) -> float:
    return max(0.0, self.total_budget - self.reserved_budget - self.spent_budget)


class BudgetManager:
  def __init__(self, total_budget: float = 1000.0) -> None:
    self._state = BudgetState(total_budget=float(total_budget))

  def reserve(self, amount: float) -> bool:
    if amount <= self._state.available_budget:
      self._state.reserved_budget += amount
      return True
    return False

  def commit_spend(self, amount: float) -> bool:
    if amount <= self._state.available_budget + self._state.reserved_budget:
      self._state.spent_budget += amount
      self._state.reserved_budget = max(0.0, self._state.reserved_budget - amount)
      return True
    return False

  def state(self) -> BudgetState:
    return BudgetState(
      total_budget=self._state.total_budget,
      reserved_budget=self._state.reserved_budget,
      spent_budget=self._state.spent_budget,
    )
