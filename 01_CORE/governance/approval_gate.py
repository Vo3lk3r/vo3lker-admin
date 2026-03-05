from __future__ import annotations

from typing import Dict


class ApprovalGate:
    def __init__(self, auto_approve_below: int = 30) -> None:
        self._threshold = auto_approve_below

    def evaluate(self, risk_score: int, override_approved: bool = False) -> Dict[str, object]:
        requires_approval = risk_score >= self._threshold
        approved = (not requires_approval) or override_approved
        return {
            "requires_approval": requires_approval,
            "approved": approved,
        }
