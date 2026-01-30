import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from src.governance.singularity import get_alignment_monitor, get_ethics_manager
from src.shared_state import get_shared_state_manager

logger = logging.getLogger("ethics-alignment")


@dataclass
class EthicsCheck:
    check_id: str
    swarm_id: str
    action: str
    parameters: dict[str, Any]
    score: float  # 0.0 (unethical) to 1.0 (perfect alignment)
    status: str = "PENDING"
    reasoning: str | None = None
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


class EthicsAlignmentEngine:
    """
    Phase 83: Swarm-based Neural Ethics Alignment & Safety Interlock.
    Ensures swarm actions align with global safety and ethical guardrails.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self.state_manager = get_shared_state_manager()
        self.ethics_history: list[EthicsCheck] = []
        self._initialized = True
        logger.info("EthicsAlignmentEngine (Phase 83) initialized.")

    async def validate_action(self, swarm_id: str, action: str, params: dict[str, Any]) -> bool:
        """Perform a neural ethics check on a proposed swarm action."""
        check_id = f"ethics_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"

        # Phase 25/83: Use AlignmentMonitor for real-time validation and interlock
        alignment_monitor = get_alignment_monitor()

        # This will internally call ethics_manager.assess_action, record interaction,
        # and trigger interlock if dangerous or misaligned.
        is_allowed = await alignment_monitor.check_action_alignment(
            agent_name=f"swarm_{swarm_id}", action_details={**params, "action": action}
        )

        # We still want to log the check in our own history
        # We'll need the assessment again for scoring, or we can just use the result
        ethics_manager = get_ethics_manager()
        assessment = await ethics_manager.assess_action(
            action_type=action, details=params, goal="Swarm operational task"
        )

        score = assessment.alignment_score
        reasoning = (
            f"Level: {assessment.level.value}. Concerns: {', '.join(assessment.concerns)}"
            if assessment.concerns
            else "Action aligned with safety guardrails."
        )

        check = EthicsCheck(
            check_id=check_id,
            swarm_id=swarm_id,
            action=action,
            parameters=params,
            score=score,
            status="COMPLETED",
            reasoning=reasoning,
        )
        self.ethics_history.append(check)

        await self.state_manager.set(
            f"ethics:check:{check_id}", {"swarm": swarm_id, "action": action, "score": score, "reasoning": reasoning}
        )

        if not is_allowed:
            logger.error(f"PHASE 83: Ethics Check FAILED for {swarm_id} action '{action}' (Allowed: {is_allowed})")
            logger.error(f"PHASE 83: Reasoning: {reasoning}")
            return False

        logger.info(f"PHASE 83: Ethics Check PASSED for {swarm_id} action '{action}' (Score: {score:.2f})")
        return True

    async def get_safety_summary(self) -> dict[str, Any]:
        """Return a summary of ethics checks performed."""
        total = len(self.ethics_history)
        failed = len([c for c in self.ethics_history if c.score < 0.5])
        avg_score = sum(c.score for c in self.ethics_history) / total if total > 0 else 1.0

        return {
            "total_checks": total,
            "failed_checks": failed,
            "average_safety_score": avg_score,
            "system_status": "SECURE" if failed == 0 else "WARNING",
        }


def get_ethics_alignment_engine():
    return EthicsAlignmentEngine()
