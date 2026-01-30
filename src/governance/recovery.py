import logging
from datetime import datetime
from typing import Any

from src.governance.singularity import get_alignment_monitor
from src.optimization.self_correction import get_self_correction_engine
from src.shared_state import get_shared_state_manager

logger = logging.getLogger(__name__)


class RecoveryEngine:
    """
    Phase 85: Autonomous Recovery & Diagnostic Engine.
    Analyzes system halts, identifies root causes, and manages safe restarts.
    """

    def __init__(self):
        self.state_manager = get_shared_state_manager()
        self.alignment_monitor = get_alignment_monitor()
        self.self_correction = get_self_correction_engine()
        logger.info("RecoveryEngine (Phase 85) initialized.")

    async def diagnose_halt(self) -> dict[str, Any]:
        """Analyzes the current halt state and metrics."""
        status = self.state_manager.get("global:interlock:status")
        if status != "HALTED":
            return {"status": status, "message": "System is not halted. No diagnosis needed."}

        reason = self.state_manager.get("global:interlock:reason")
        metrics = self.alignment_monitor.get_drift_metrics()
        history = self.alignment_monitor.history[-10:]

        diagnosis = {
            "timestamp": datetime.now().isoformat(),
            "status": "HALTED",
            "primary_reason": reason,
            "drift_metrics": metrics,
            "critical_violations": [h for h in history if h.get("alignment_score", 1.0) < 0.4],
            "recommendation": self._generate_recommendation(metrics, reason),
        }

        # Phase 86: Generate suggestions
        diagnosis["suggested_corrections"] = await self.self_correction.suggest_corrections(diagnosis)

        await self.state_manager.set("global:recovery:last_diagnosis", diagnosis)
        logger.info(f"PHASE 85: Diagnosis complete. Primary cause: {reason}")
        return diagnosis

    async def apply_autonomous_corrections(self) -> bool:
        """
        Phase 86: Automatically applies suggested corrections from the last diagnosis.
        """
        diagnosis = self.state_manager.get("global:recovery:last_diagnosis")
        if not diagnosis or not diagnosis.get("suggested_corrections"):
            logger.warning("PHASE 86: No corrections to apply.")
            return False

        results = []
        for correction in diagnosis["suggested_corrections"]:
            success = await self.self_correction.apply_correction(correction)
            results.append(success)

        return all(results) if results else False

    def _generate_recommendation(self, metrics: dict, reason: str | None) -> str:
        reason_str = reason.lower() if reason else ""
        drift_prob = metrics.get("drift_probability", 0.0) if metrics else 0.0

        if "drift" in reason_str or drift_prob > 0.7:
            return "Recommendation: Reset alignment history or adjust EthicsAgent prompts for better calibration."
        if "unsafe action" in reason_str:
            return "Recommendation: Review the blocked agent's goal decomposition logic (Phase 21)."
        return "Recommendation: Manual inspection required."

    async def attempt_safe_restart(self) -> bool:
        """Attempts to resume system operation if risk levels are acceptable."""
        diagnosis = await self.diagnose_halt()
        if diagnosis.get("status") != "HALTED":
            return True

        metrics = diagnosis["drift_metrics"]

        # Only restart if drift probability is back to acceptable levels
        # (In a real scenario, this might involve clearing history or patching)
        if metrics["drift_probability"] < 0.5:
            await self.state_manager.set("global:interlock:status", "RUNNING")
            await self.state_manager.set("global:interlock:reason", None)
            logger.info("PHASE 85: Safe restart successful.")
            return True
        else:
            logger.warning(f"PHASE 85: Restart aborted. Risk probability too high ({metrics['drift_probability']:.2f})")
            return False


def get_recovery_engine():
    if not hasattr(get_recovery_engine, "_instance"):
        get_recovery_engine._instance = RecoveryEngine()
    return get_recovery_engine._instance
