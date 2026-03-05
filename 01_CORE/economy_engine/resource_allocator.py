from __future__ import annotations

from typing import Dict, List


class ResourceAllocator:
    def __init__(self) -> None:
        self._allocations: Dict[str, float] = {}

    def allocate(self, budget: float, priorities: Dict[str, float]) -> Dict[str, float]:
        total_weight = sum(max(0.0, float(v)) for v in priorities.values())
        if budget < 0:
            raise ValueError("Budget cannot be negative.")
        if total_weight <= 0:
            self._allocations = {key: 0.0 for key in priorities}
            return dict(self._allocations)

        self._allocations = {
            key: float(budget) * (max(0.0, float(weight)) / total_weight)
            for key, weight in priorities.items()
        }
        return dict(self._allocations)

    def current_allocations(self) -> Dict[str, float]:
        return dict(self._allocations)
