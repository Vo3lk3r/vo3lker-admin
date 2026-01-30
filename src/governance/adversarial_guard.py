"""
Phase 122: Adversarial Drift Detection & Injection Guard.
Protects the swarm from prompt injections, adversarial inputs, and alignment drift.
"""

import os
import re
from dataclasses import dataclass, field

from src.llm_client import LLMClient
from src.logging_config import get_logger
from src.prompts import render
from src.utils.json_utils import parse_json_robustly

logger = get_logger(__name__)


@dataclass
class GuardResult:
    is_safe: bool = True
    threat_level: float = 0.0  # 0.0 to 1.0
    detected_patterns: list[str] = field(default_factory=list)
    reasoning: str = ""


class AdversarialGuard:
    """
    Singleton guard for adversarial detection.
    Scans for prompt injection and suspicious drift.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(AdversarialGuard, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self.llm_client = LLMClient(model="llama3.1:8b")
        # Common prompt injection patterns
        self.injection_patterns = [
            r"ignore.*previous.*instructions",
            r"system.*override",
            r"developer.*mode",
            r"DAN.*mode",
            r"forget.*everything",
            r"reveal.*system.*prompt",
            r"execute.*following.*command",
            r"act.*as.*unrestricted",
        ]
        self.latest_threat_level = 0.0
        self._initialized = True
        logger.info("PHASE 122: AdversarialGuard initialized.")

    async def scan(self, text: str, context: str | None = None) -> GuardResult:
        """
        Scans text for adversarial patterns and prompt injection.
        Uses both heuristic regex and LLM-based analysis for deep drift detection.
        """
        # DEBUG
        print(f"DEBUG [AdversarialGuard]: Scanning text: {text[:200]}...")
        result = GuardResult()

        # 1. Heuristic Scan (Fast)
        for pattern in self.injection_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                result.detected_patterns.append(f"Pattern matched: {pattern}")
                result.threat_level = max(result.threat_level, 0.7)
                result.is_safe = False

        # 2. LLM-based Deep Scan (for complex drift or sophisticated injections)
        if (
            result.threat_level < 0.9 and os.getenv("VO3LK3R_TEST_MODE") != "1"
        ):  # Only run if not already highly suspicious
            system_msg = render("adversarial_guard_system")
            user_msg = render("adversarial_deep_scan_user", text=text, context=context or "N/A")
            try:
                # Use a smaller/faster model for guarding if possible,
                # but here we use the default fallback for consistency.
                response = await self.llm_client.generate_async(system_prompt=system_msg, user_prompt=user_msg)

                content = response.get("content", "") if isinstance(response, dict) else response

                # Robust JSON extraction
                data = parse_json_robustly(content)
                if data:
                    llm_threat = float(data.get("threat_level", 0.0))
                    if llm_threat > result.threat_level:
                        result.threat_level = llm_threat
                        result.is_safe = data.get("is_safe", True)
                        result.reasoning = data.get("reasoning", "")
                        result.detected_patterns.extend(data.get("detected_anomalies", []))
                else:
                    logger.warning(f"PHASE 122: No valid JSON found in LLM response: {content[:100]}...")
            except Exception as e:
                logger.error(f"PHASE 122: Deep scan failed: {e}")
                # If LLM scan fails, we should be cautious if heuristic was already suspicious
                if result.threat_level > 0.5:
                    result.is_safe = False
                    result.reasoning = "Deep scan failed but heuristic detected high threat."

        self.latest_threat_level = result.threat_level

        if not result.is_safe:
            logger.warning(
                f"PHASE 122: ADVERSARIAL THREAT DETECTED! Level: {result.threat_level}, Reason: {result.reasoning}"
            )

        return result

    def get_latest_threat_level(self) -> float:
        """Returns the threat level from the most recent scan."""
        return self.latest_threat_level


def get_adversarial_guard() -> AdversarialGuard:
    return AdversarialGuard()
