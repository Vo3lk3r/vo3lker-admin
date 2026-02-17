"""
Phase 146: AI-Powered Security Anomaly Detection.
Integrates with QuantumResilienceManager to identify patterns of attack.
"""

import asyncio
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from src.llm_client import LLMClient
from src.logging_config import get_logger
from src.shared_state import get_shared_state_manager

logger = get_logger(__name__)


@dataclass
class SecurityEvent:
    event_type: str
    details: dict[str, Any]
    timestamp: float = field(default_factory=time.time)


class SecurityAnomalyDetector:
    """
    Analyzes security-related events using AI to detect sophisticated attacks
    like brute-force, lattice-basis reduction attempts, or timing attacks.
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
        self.llm = LLMClient()
        self.state_manager = get_shared_state_manager()
        self.event_buffer: list[SecurityEvent] = []
        self._lock = asyncio.Lock()
        self._initialized = True
        logger.info("PHASE 146: SecurityAnomalyDetector initialized.")

    async def record_event(self, event_type: str, details: dict[str, Any]):
        """Records a security event for later analysis."""
        async with self._lock:
            event = SecurityEvent(event_type=event_type, details=details)
            self.event_buffer.append(event)

            # Keep buffer manageable
            if len(self.event_buffer) > 100:
                self.event_buffer = self.event_buffer[-100:]

        # If critical event, trigger immediate analysis
        if details.get("critical", False) or event_type == "decryption_failure":
            asyncio.create_task(self.analyze_events())

    async def analyze_events(self):
        """Uses LLM to analyze the recent event buffer for anomalies."""
        async with self._lock:
            if not self.event_buffer:
                return
            events_to_analyze = [
                {"type": e.event_type, "details": e.details, "time": datetime.fromtimestamp(e.timestamp).isoformat()}
                for e in self.event_buffer
            ]
            # We don't clear the buffer yet to allow for overlapping patterns
            # but we could if we wanted a "per-batch" analysis.

        try:
            system_prompt = (
                "You are VO3LK3R_SECURITY_ANALYST. Your goal is to detect sophisticated cyber attacks "
                "in a quantum-resilient agent system. Analyze the provided event logs for patterns like "
                "timing attacks, brute-force attempts on lattice encryption, or unusual agent behavior. "
                "If you detect an anomaly, start your response with 'ANOMALY_DETECTED' followed by details."
            )

            user_prompt = f"Analyze these security events and report any anomalies:\n{events_to_analyze}"

            # Using generate_async if available
            if hasattr(self.llm, "generate_async"):
                response = await self.llm.generate_async(
                    system_prompt=system_prompt, user_prompt=user_prompt, max_tokens=300, temperature=0.1
                )
            else:
                # Fallback to synchronous generate if needed
                response = self.llm.generate(
                    system_prompt=system_prompt, user_prompt=user_prompt, max_tokens=300, temperature=0.1
                )

            if response and "content" in response:
                analysis = response["content"]
                if "ANOMALY_DETECTED" in analysis.upper():
                    logger.error(f"PHASE 146: SECURITY ANOMALY DETECTED!\nAnalysis: {analysis}")
                    await self._trigger_hardening(analysis)
                else:
                    logger.info("PHASE 146: Security analysis completed. No anomalies detected.")

        except Exception as e:
            logger.warning(f"PHASE 146: Security analysis failed: {e}")

    async def _trigger_hardening(self, analysis: str):
        """Triggers system hardening based on AI analysis."""
        # Update shared state to alert other agents
        await self.state_manager.set(
            "security:anomaly_alert",
            {"analysis": analysis, "timestamp": datetime.now().isoformat(), "status": "ACTIVE"},
        )

        # Integration with SecurityHardeningEngine
        try:
            from src.agents.security_hardening import SecurityHardeningEngine

            engine = SecurityHardeningEngine()
            # Simulated swarm_id for system-wide hardening
            await engine.audit_swarm("system_core", {"suspicious_actions": 10, "analysis": analysis})
        except ImportError:
            logger.warning("PHASE 146: SecurityHardeningEngine not available for trigger.")


def get_anomaly_detector() -> SecurityAnomalyDetector:
    return SecurityAnomalyDetector()
