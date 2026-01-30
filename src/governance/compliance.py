"""
Phase 110: Legal & Compliance Guardrails.
Validates system actions and generated content against licensing and DSGVO standards.
"""

import logging
import re
from typing import Any

logger = logging.getLogger("ComplianceGuardrails")


class ComplianceGuardrails:
    """
    Ensures that generated code and content adhere to legal and privacy standards.
    """

    # Common PII patterns (Regex)
    PII_PATTERNS = {
        "email": r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
        "phone": r"\+?\d{1,4}?[-.\s]?\(?\d{1,3}?\)?[-.\s]?\d{1,4}[-.\s]?\d{1,4}[-.\s]?\d{1,9}",
        "ipv4": r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b",
        "credit_card": r"\b(?:\d[ -]*?){13,16}\b",
    }

    # License blacklist/whitelist (Simplified)
    FORBIDDEN_LICENSES = ["GPL-3.0", "AGPL-3.0"]  # Example of restrictive licenses
    REQUIRED_ATTRIBUTIONS = ["MIT", "Apache-2.0"]

    def validate_content(self, content: str) -> dict[str, Any]:
        """
        Scans content for PII and legal compliance.
        """
        pii_found = {}
        for pii_type, pattern in self.PII_PATTERNS.items():
            matches = re.findall(pattern, content)
            if matches:
                pii_found[pii_type] = len(matches)

        is_compliant = len(pii_found) == 0

        return {
            "is_compliant": is_compliant,
            "pii_detected": pii_found,
            "status": "PASS" if is_compliant else "WARN",
            "message": "Content is compliant" if is_compliant else f"Potential PII detected: {list(pii_found.keys())}",
        }

    def validate_patch(self, patch: str) -> dict[str, Any]:
        """
        Validates a code patch for licensing issues.
        """
        license_warnings = []

        # Check for license headers in the patch
        for license_name in self.FORBIDDEN_LICENSES:
            if license_name.lower() in patch.lower():
                license_warnings.append(f"Forbidden license detected: {license_name}")

        is_safe = len(license_warnings) == 0

        return {"is_safe": is_safe, "warnings": license_warnings, "status": "PASS" if is_safe else "FAIL"}

    def check_compliance(self, content: str) -> bool:
        """Alias for validate_content that returns boolean."""
        result = self.validate_content(content)
        return result["is_compliant"]


# Singleton
_guardrails = None


def get_compliance_guardrails():
    global _guardrails
    if _guardrails is None:
        _guardrails = ComplianceGuardrails()
    return _guardrails
