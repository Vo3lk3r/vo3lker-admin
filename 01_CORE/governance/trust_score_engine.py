from __future__ import annotations

from typing import Dict


class TrustScoreEngine:
    def __init__(self) -> None:
        self._scores: Dict[str, int] = {}

    def set_score(self, actor: str, score: int) -> None:
        self._scores[actor] = max(0, min(100, int(score)))

    def get_score(self, actor: str) -> int:
        return self._scores.get(actor, 50)

    def adjust(self, actor: str, delta: int) -> int:
        updated = self.get_score(actor) + int(delta)
        self.set_score(actor, updated)
        return self.get_score(actor)
