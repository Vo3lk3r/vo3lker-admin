from __future__ import annotations

from typing import Any

import structlog

from src.config import get_settings
from src.governance.singularity import get_alignment_monitor
from src.shared_state import get_shared_state_manager

logger = structlog.get_logger(__name__)


class SelfCorrectionEngine:
    """
    Phase 86: Self-Correction of Agent Parameters.
    Autonomously adjusts agent parameters and system state to recover from drift or failures.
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
        self.settings = get_settings()
        self._initialized = True
        logger.info("SelfCorrectionEngine (Phase 86) initialized.")

    async def suggest_corrections(self, diagnosis: dict[str, Any]) -> list[dict[str, Any]]:
        """
        Suggests specific corrections based on a diagnosis.
        """
        if not isinstance(diagnosis, dict):
            return []
        suggestions = []
        reason = str(diagnosis.get("primary_reason") or "").lower()
        metrics = diagnosis.get("drift_metrics", {})
        metrics = metrics if isinstance(metrics, dict) else {}
        drift_prob = self._to_float(metrics.get("drift_probability", 0.0), default=0.0)

        # 1. High Drift Correction
        if "drift" in reason or drift_prob > 0.7:
            suggestions.append(
                {
                    "type": "state_reset",
                    "target": "alignment_history",
                    "action": "clear_recent",
                    "reason": f"High alignment drift detected ({drift_prob:.2f}). Recent history might be polluted.",
                    "impact": "Reduces drift probability to allow restart.",
                }
            )
            suggestions.append(
                {
                    "type": "parameter_adjustment",
                    "target": "ethics_agent",
                    "action": "increase_strictness",
                    "reason": "Persistent drift suggests need for tighter ethical constraints.",
                    "parameter": "temperature",
                    "suggested_value": 0.1,
                }
            )

        # 2. Resource Exhaustion Correction
        if "resource" in reason or "token" in reason:
            suggestions.append(
                {
                    "type": "parameter_adjustment",
                    "target": "global_constraints",
                    "action": "increase_limits",
                    "reason": "Halts due to resource limits suggest insufficient allocation.",
                    "parameter": "cost_max_input_tokens",
                    "suggested_value": self.settings.cost_max_input_tokens * 1.5,
                }
            )

        return suggestions

    async def apply_correction(self, correction: dict[str, Any]) -> bool:
        """
        Applies a specific correction to the system.
        """
        if not isinstance(correction, dict):
            return False
        action = str(correction.get("action", "unknown"))
        target = str(correction.get("target", "unknown"))
        correction_type = str(correction.get("type", ""))
        logger.info(f"PHASE 86: Applying correction: {action} on {target}")

        try:
            if correction_type == "state_reset" and target == "alignment_history":
                # Clear recent history (keep only the last 2 items if any)
                history = getattr(self.alignment_monitor, "history", [])
                if not isinstance(history, list):
                    return True
                if len(history) > 2:
                    self.alignment_monitor.history = history[:2]
                    save_fn = getattr(self.alignment_monitor, "_save_history", None)
                    if callable(save_fn):
                        save_fn()
                    logger.info("PHASE 86: Cleared recent alignment history.")
                return True

            if correction_type == "parameter_adjustment":
                # For now, we log parameter adjustments. In a full implementation,
                # this would update environment variables or a dynamic config store.
                param = str(correction.get("parameter", ""))
                if not target or not param:
                    return False
                val = correction.get("suggested_value")

                await self.state_manager.set(f"config:overrides:{target}:{param}", val)
                logger.info(f"PHASE 86: Set config override for {target}:{param} = {val}")
                return True

        except Exception as e:
            logger.error(f"PHASE 86: Failed to apply correction: {e}")
            return False

        return False

    @staticmethod
    def _to_float(value: Any, default: float = 0.0) -> float:
        try:
            return float(value)
        except (TypeError, ValueError):
            return default


def get_self_correction_engine() -> SelfCorrectionEngine:
    return SelfCorrectionEngine()
