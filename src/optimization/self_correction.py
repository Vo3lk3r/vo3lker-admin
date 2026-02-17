from __future__ import annotations

from datetime import datetime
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

    def __init__(self, nas_manager: Any = None):
        if self._initialized:
            return
        self.state_manager = get_shared_state_manager()
        self.alignment_monitor = get_alignment_monitor()
        self.settings = get_settings()

        # PHASE 146: Integrate NASManager for intelligent corrections
        if nas_manager:
            self.nas_manager = nas_manager
        else:
            try:
                from src.agents.nas_manager import get_nas_manager

                self.nas_manager = get_nas_manager()
            except ImportError:
                self.nas_manager = None

        self._initialized = True
        logger.info("SelfCorrectionEngine (Phase 86) initialized with NAS integration.")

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
        agent_name = diagnosis.get("failed_agent")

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

        # 3. Execution Failure (Deterministic common patterns)
        if reason == "execution_failure":
            error_msg = str(diagnosis.get("error", "")).lower()
            diagnosis.get("last_input", {})

            # Pattern: Missing Field / Required Argument
            if "missing" in error_msg or "required" in error_msg:
                # Try to extract the field name
                import re

                field_match = re.search(r"'(.*?)'", error_msg)
                if field_match:
                    field_name = field_match.group(1)
                    suggestions.append(
                        {
                            "type": "input_modification",
                            "target": agent_name,
                            "action": "provide_missing_field",
                            "reason": f"Error suggests missing field: {field_name}",
                            "parameter": field_name,
                            "suggested_value": "placeholder_autocorrected",
                        }
                    )

            # Pattern: Rate Limit / Timeout
            if "rate limit" in error_msg or "timeout" in error_msg or "too many requests" in error_msg:
                suggestions.append(
                    {
                        "type": "parameter_adjustment",
                        "target": agent_name,
                        "action": "increase_retry_delay",
                        "reason": "Execution failure due to rate limits or timeout.",
                        "parameter": "retry_delay",
                        "suggested_value": self.settings.cost_retry_delay * 2.0,
                    }
                )

        # 4. PHASE 146: Intelligent Agent Architecture Correction
        if agent_name and self.nas_manager:
            task_context = diagnosis.get("last_input", "unknown task")

            # PHASE 131: Check if this is a repetitive failure
            correction_history = self.state_manager.get("nas.requests.correction", [])
            recent_failures = [h for h in correction_history if h.get("agent_id") == agent_name]

            is_repetitive = len(recent_failures) >= 2
            category = f"correction_{agent_name}"
            if is_repetitive:
                category = f"deep_optimization_{agent_name}"
                logger.warning(
                    f"PHASE 131: Repetitive failure for {agent_name} detected. Triggering deep NAS optimization."
                )

            arch = await self.nas_manager.search_optimal_architecture(task=str(task_context), category=category)

            suggestions.append(
                {
                    "type": "architecture_optimization",
                    "target": agent_name,
                    "action": "reconfigure_agent",
                    "reason": f"NAS suggested {'DEEP ' if is_repetitive else ''}optimization: {arch.reasoning}",
                    "suggested_config": {
                        "model_tier": arch.model_tier,
                        "prompt_strategy": arch.prompt_strategy,
                        "temperature": arch.temperature,
                        "max_tokens": arch.max_tokens,
                    },
                }
            )

            # PHASE 131: Record architectural correction request for NAS tracking
            reqs = self.state_manager.get("nas.requests.correction", [])
            reqs.append(
                {
                    "agent_id": agent_name,
                    "timestamp": datetime.now().isoformat(),
                    "reason": reason,
                    "suggested_arch": arch.reasoning,
                    "is_repetitive": is_repetitive,
                }
            )
            await self.state_manager.set("nas.requests.correction", reqs[-20:])  # Keep last 20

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
                param = str(correction.get("parameter", ""))
                if not target or not param:
                    return False
                val = correction.get("suggested_value")

                await self.state_manager.set(f"config:overrides:{target}:{param}", val)
                logger.info(f"PHASE 86: Set config override for {target}:{param} = {val}")
                return True

            if correction_type == "architecture_optimization":
                # Apply dynamic configuration overrides in the state manager
                config_overrides = correction.get("suggested_config", {})
                for param, value in config_overrides.items():
                    key = f"config:overrides:{target}:{param}"
                    await self.state_manager.set(
                        key, value, agent_name="self_correction", change_summary=f"NAS Optimization for {target}"
                    )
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
