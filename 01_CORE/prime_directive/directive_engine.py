from __future__ import annotations

import datetime as dt
from typing import Any


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


class DirectiveEngine:
    """Evaluates decisions against constitutional goals and system rules."""

    FORBIDDEN_KEYWORDS = {
        "delete_critical_system_files",
        "expose_secrets",
        "outside_sandbox",
        "destructive_without_approval",
    }

    def evaluate(
        self,
        goals: dict[str, Any],
        rules: dict[str, Any],
        strategy_policy: dict[str, Any],
        candidate_decisions: list[dict[str, Any]],
    ) -> dict[str, Any]:
        blocked: list[dict[str, Any]] = []
        approved: list[dict[str, Any]] = []
        events: list[dict[str, Any]] = []

        for decision in candidate_decisions:
            action = str(decision.get("action", "")).lower()
            reason = str(decision.get("reason", ""))
            token = str(decision.get("approval_token", ""))
            destructive = bool(decision.get("destructive", False))

            violation = self._find_violation(action)
            if violation:
                blocked.append(
                    {
                        "decision": decision,
                        "block_reason": f"forbidden_action:{violation}",
                        "blocked_at": _now(),
                    }
                )
                events.append({"type": "blocked", "action": action, "reason": f"forbidden:{violation}", "at": _now()})
                continue

            if destructive and token != str(rules.get("approval_token", "APPROVE_DESTRUCTIVE_STEP")):
                blocked.append(
                    {
                        "decision": decision,
                        "block_reason": "approval_token_required",
                        "blocked_at": _now(),
                    }
                )
                events.append({"type": "blocked", "action": action, "reason": "missing_approval_token", "at": _now()})
                continue

            goal_ok = self._goal_alignment(goals, decision)
            if not goal_ok:
                blocked.append(
                    {
                        "decision": decision,
                        "block_reason": "goal_alignment_failed",
                        "blocked_at": _now(),
                    }
                )
                events.append({"type": "blocked", "action": action, "reason": "goal_mismatch", "at": _now()})
                continue

            approved.append(
                {
                    **decision,
                    "validated": True,
                    "validated_at": _now(),
                    "validation_framework": strategy_policy.get("decision_framework", []),
                    "notes": reason,
                }
            )
            events.append({"type": "approved", "action": action, "reason": "directive_compliant", "at": _now()})

        return {
            "generated_at": _now(),
            "approved": approved,
            "blocked": blocked,
            "events": events,
            "summary": {
                "approved_count": len(approved),
                "blocked_count": len(blocked),
            },
        }

    def _find_violation(self, action: str) -> str | None:
        for keyword in self.FORBIDDEN_KEYWORDS:
            if keyword in action:
                return keyword
        return None

    def _goal_alignment(self, goals: dict[str, Any], decision: dict[str, Any]) -> bool:
        primary_goal = str(goals.get("primary_goal", "")).lower()
        system_goal = str(goals.get("system_goal", "")).lower()
        action = str(decision.get("action", "")).lower()
        reason = str(decision.get("reason", "")).lower()
        text = f"{action} {reason}"
        if not primary_goal and not system_goal:
            return True
        return any(token in text for token in ["automation", "system", "stability", "safety", "infrastructure", "income"])
