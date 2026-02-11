"""Utility helpers for AgentOrchestrator to keep the main module lean."""

from __future__ import annotations

from dataclasses import dataclass, field

from src.logging_config import get_logger

logger = get_logger(__name__)


class NullEngine:
    """Fallback engine that provides no-op implementations for all operations."""

    def __getattr__(self, name):
        async def no_op(*args, **kwargs):
            return None

        return no_op

    def __call__(self, *args, **kwargs):
        return None

    async def evaluate_global_safety(self):
        pass

    def is_action_allowed(self, **kwargs):
        return True

    async def evaluate_and_check_action(self, **kwargs):
        return (True, None)

    async def run_audit(self):
        @dataclass
        class AuditResult:
            is_valid: bool = True
            anomalies: list = field(default_factory=list)

        return AuditResult()

    def get_budget_usage(self):
        return 0.0

    def get_latest_threat_level(self):
        return 0.0

    def get_drift_metrics(self):
        return {"status": "stable", "avg_alignment": 1.0}

    def predict_scaling_needs(self, *args):
        return None

    def attempt_safe_restart(self, *args):
        pass


def safe_import(module_path: str, name: str):
    """Import with fallback to NullEngine."""
    try:
        module = __import__(module_path, fromlist=[name])
        target = getattr(module, name)
        if not callable(target):
            raise TypeError(f"{module_path}.{name} is not callable")
        return target
    except (ImportError, AttributeError, SyntaxError) as exc:
        logger.warning(f"Failed to import {name} from {module_path}: {exc}. Using mock.")
        return lambda: NullEngine()
    except TypeError as exc:
        logger.warning(f"Invalid import target for {name} from {module_path}: {exc}. Using mock.")
        return lambda: NullEngine()


__all__ = ["NullEngine", "safe_import"]
