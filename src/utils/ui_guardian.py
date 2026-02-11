"""
Phase 110: Multi-modal UI-Guardian.
Validates the dashboard UI for consistency and functional integrity.
"""

import logging
from typing import Any

logger = logging.getLogger("UIGuardian")


class UIGuardian:
    """
    Validates UI components and dashboard state.
    """

    def __init__(self):
        self.critical_components = [
            "Workflow Trigger",
            "State Inspector",
            "Dependency Visualizer",
            "Memory Mesh Control",
        ]

    def validate_dashboard_state(self, component_status: dict[str, bool]) -> dict[str, Any]:
        """
        Checks if all critical dashboard components are active.
        """
        if not isinstance(component_status, dict):
            component_status = {}

        normalized_status = {self._normalize_name(k): bool(v) for k, v in component_status.items()}
        normalized_critical = []
        seen = set()
        for comp in self.critical_components:
            comp_norm = self._normalize_name(comp)
            if comp_norm not in seen:
                normalized_critical.append(comp_norm)
                seen.add(comp_norm)

        missing = [comp for comp in normalized_critical if not normalized_status.get(comp, False)]

        is_healthy = len(missing) == 0

        return {
            "is_healthy": is_healthy,
            "missing_components": missing,
            "status": "OK" if is_healthy else "ERROR",
            "message": "Dashboard UI is fully functional" if is_healthy else f"UI Degradation: Missing {missing}",
        }

    async def perform_visual_check(self, screenshot_data: Any = None) -> dict[str, Any]:
        """
        Placeholder for future multi-modal (vision) check.
        Currently performs a simulated validation.
        """
        logger.info("PHASE 110: Performing visual UI check (Simulated)")

        # In a real scenario, this would send screenshot_data to a Vision LLM
        # and ask if the UI looks broken or has overlapping elements.

        return {"visual_integrity": 1.0, "anomalies_detected": [], "status": "SUCCESS"}

    @staticmethod
    def _normalize_name(name: Any) -> str:
        return " ".join(str(name or "").strip().lower().split())


# Singleton
_guardian = None


def get_ui_guardian():
    global _guardian
    if _guardian is None:
        _guardian = UIGuardian()
    return _guardian
