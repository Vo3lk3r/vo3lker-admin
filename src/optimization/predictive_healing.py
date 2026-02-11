from __future__ import annotations

import asyncio

import structlog

from src.governance.recovery import get_recovery_engine
from src.governance.singularity import get_alignment_monitor
from src.optimization.self_correction import get_self_correction_engine
from src.shared_state import get_shared_state_manager

logger = structlog.get_logger(__name__)


class PredictiveSelfHealingEngine:
    """
    Phase 87: Predictive Self-Healing.
    Combines predictive analytics (Phase 13) with self-correction (Phase 86)
    to prevent system halts or automatically resolve them.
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
        self.alignment_monitor = get_alignment_monitor()
        self.self_correction = get_self_correction_engine()
        self.recovery = get_recovery_engine()
        self._initialized = True
        logger.info("PredictiveSelfHealingEngine (Phase 87) initialized.")

    async def check_and_heal(self):
        """
        Periodically checks system health and drift predictions to apply
        pre-emptive or reactive healing.
        """
        metrics = self.alignment_monitor.get_drift_metrics()
        metrics = metrics if isinstance(metrics, dict) else {}
        drift_prob = self._to_float(metrics.get("drift_probability", 0.0), default=0.0)
        status = str(self.state_manager.get("global:interlock:status") or "")
        loop = asyncio.get_running_loop()

        # 1. Pre-emptive Healing (Prevent Halt)
        if status == "STABLE" and drift_prob > 0.5:
            logger.warning(f"PHASE 87: PRE-EMPTIVE HEALING TRIGGERED. Drift Probability: {drift_prob:.2f}")
            diagnosis = {"primary_reason": "High drift prediction (pre-emptive)", "drift_metrics": metrics}
            suggestions = await self.self_correction.suggest_corrections(diagnosis)
            if not isinstance(suggestions, list):
                suggestions = []
            for suggestion in suggestions:
                await self.self_correction.apply_correction(suggestion)

            # Record the healing action
            await self.state_manager.set(
                "global:healing:last_action",
                {
                    "timestamp": loop.time(),
                    "type": "pre-emptive",
                    "drift_prob": drift_prob,
                    "corrections_applied": len(suggestions),
                },
            )

        # 2. Automated Recovery (During Halt)
        elif status == "HALTED":
            last_healing = self.state_manager.get("global:healing:last_action")
            last_healing = last_healing if isinstance(last_healing, dict) else {}
            # Don't heal too frequently (once every 30 seconds for same halt)
            current_time = loop.time()
            if not last_healing or (current_time - last_healing.get("timestamp", 0) > 30):
                logger.info("PHASE 87: AUTOMATED RECOVERY TRIGGERED.")
                diagnosis = await self.recovery.diagnose_halt()
                diagnosis = diagnosis if isinstance(diagnosis, dict) else {}
                if diagnosis.get("suggested_corrections"):
                    await self.recovery.apply_autonomous_corrections()
                    # After correction, attempt restart if drift is low
                    metrics_after = self.alignment_monitor.get_drift_metrics()
                    metrics_after = metrics_after if isinstance(metrics_after, dict) else {}
                    if self._to_float(metrics_after.get("drift_probability", 0.0), default=0.0) < 0.4:
                        await self.recovery.attempt_safe_restart()
                        await self.state_manager.set(
                            "global:healing:last_action",
                            {"timestamp": current_time, "type": "reactive_recovery", "success": True},
                        )

    @staticmethod
    def _to_float(value, default: float = 0.0) -> float:
        try:
            return float(value)
        except (TypeError, ValueError):
            return default


def get_predictive_healing_engine() -> PredictiveSelfHealingEngine:
    return PredictiveSelfHealingEngine()
