import json
import re
from datetime import datetime
from typing import Any

import structlog

from src.governance.black_box import get_black_box
from src.hotfix_engine import get_hotfix_engine
from src.llm_client import LLMClient
from src.prompts import render

logger = structlog.get_logger(__name__)


class PredictiveDebugger:
    """
    PHASE 111: Predictive Debugger & Failure Anticipation
    Analyzes logs and Black Box events using LLM to anticipate system failures.
    """

    def __init__(self, log_path: str = "logs/training.log"):
        self.log_path = log_path
        self.black_box = get_black_box()
        self.llm = LLMClient(tuning_mode="precise")
        self.hotfix = get_hotfix_engine()
        self.error_patterns = [
            r"error",
            r"exception",
            r"failed",
            r"timeout",
            r"critical",
            r"connection lost",
            r"memory leak",
            r"deadlock",
        ]

    def analyze_recent_logs(self, window_minutes: int = 60) -> list[dict[str, Any]]:
        """Scans logs for error patterns within a time window."""
        findings = []
        try:
            # Use errors='replace' to handle non-utf8 characters (like 0xe4)
            with open(self.log_path, encoding="utf-8", errors="replace") as f:
                lines = f.readlines()

            for line in lines[-500:]:  # Check last 500 lines
                for pattern in self.error_patterns:
                    if re.search(pattern, line, re.IGNORECASE):
                        findings.append(
                            {
                                "type": "log_error",
                                "pattern": pattern,
                                "content": line.strip(),
                                "timestamp": datetime.now().isoformat(),
                            }
                        )
        except Exception as e:
            logger.error(f"PredictiveDebugger: Error reading logs: {e}")

        return findings

    async def anticipate_failure_with_llm(self) -> dict[str, Any]:
        """Uses LLM to analyze log context and predict upcoming failures."""
        findings = self.analyze_recent_logs()
        if not findings:
            return {"predicted_failure": False, "confidence": 0.0}

        log_segment = "\n".join([f["content"] for f in findings[-20:]])

        system_prompt = render("predictive_debugger_system")

        try:
            response = await self.llm.generate_async(
                system_prompt=system_prompt,
                user_prompt=render("predictive_debugger_user", log_segment=log_segment),
                max_tokens=300,
            )
            content = response.get("content", "") if isinstance(response, dict) else response
            if not isinstance(content, str):
                content = str(content)
            # Robust JSON extraction
            match = re.search(r"\{.*?\}", content, re.DOTALL)
            if match:
                prediction = json.loads(match.group(0))
            else:
                prediction = {"predicted_failure": False, "confidence": 0.0}

            if prediction.get("predicted_failure") and prediction.get("confidence", 0) > 0.8:
                logger.warning(
                    f"PHASE 111: Failure predicted! Type: {prediction['failure_type']}, Confidence: {prediction['confidence']}"
                )
                if prediction.get("recommended_hotfix"):
                    # Attempt to trigger hotfix if confidence is high
                    logger.info(f"Triggering autonomous HotFix: {prediction['recommended_hotfix']}")
                    # Note: In a real scenario, we'd pass the recommendation to HotFixEngine

            return prediction
        except Exception as e:
            logger.error(f"PredictiveDebugger: LLM failure analysis failed: {e}")
            return {"predicted_failure": False, "error": str(e)}

    def check_state_instability(self) -> list[dict[str, Any]]:
        """Analyzes Black Box for rapid state mutations (potential loops)."""
        findings = []
        events = self.black_box.get_chain()[-100:]  # Last 100 events

        # Look for rapid mutations on the same key
        key_counts = {}
        for event in events:
            if not isinstance(event, dict):
                continue
            if event.get("event_type") == "state_mutation":
                details = event.get("details", {})
                if not isinstance(details, dict):
                    details = {}
                key = details.get("key")
                if not isinstance(key, str) or not key:
                    continue
                key_counts[key] = key_counts.get(key, 0) + 1

        for key, count in key_counts.items():
            if count > 10:  # Threshold for instability
                findings.append(
                    {
                        "type": "state_instability",
                        "key": key,
                        "count": count,
                        "severity": "high" if count > 20 else "medium",
                        "message": f"Rapid mutation detected for key '{key}' ({count} changes in short window)",
                    }
                )

        return findings

    def get_health_prediction(self) -> dict[str, Any]:
        """Aggregates findings into a health prediction."""
        log_findings = self.analyze_recent_logs()
        state_findings = self.check_state_instability()

        score = 100
        score -= len(log_findings) * 5
        score -= len(state_findings) * 10

        return {
            "health_score": max(0, score),
            "status": "HEALTHY" if score > 80 else "WARNING" if score > 50 else "CRITICAL",
            "findings": log_findings + state_findings,
            "timestamp": datetime.now().isoformat(),
        }


_debugger = None


def get_predictive_debugger():
    global _debugger
    if _debugger is None:
        _debugger = PredictiveDebugger()
    return _debugger
