"""
Error Categorization for Baseline Evaluation (P3-06).

Maps evaluation failure reason_codes to:
- ErrorCategory (from src.errors)
- ExitCode (Unix conventions)
- Actionable hints for fixing failures

This enables:
1. Stable error taxonomy across evaluations
2. Consistent exit codes for CI/CD integration
3. Developer-friendly remediation guidance
"""

from __future__ import annotations

from typing import Any

try:
    from src.errors import ErrorCategory, ExitCode

    ERRORS_AVAILABLE = True
except ImportError:
    ERRORS_AVAILABLE = False
    ErrorCategory = None  # type: ignore
    ExitCode = None  # type: ignore


# Reason code → (ErrorCategory, ExitCode, Hint)
REASON_CODE_MAPPING: dict[str, tuple[str, int, str]] = {
    # Prompt/Input Issues (CONFIG)
    "EMPTY_PROMPT": (
        "CONFIG",
        2,
        "Scenario missing prompt/command. Check input format in scenarios.jsonl.",
    ),
    "INVALID_PROMPT": (
        "CONFIG",
        2,
        "Prompt JSON invalid. Verify prompt structure matches schema.",
    ),
    # Execution Failures (RUNTIME)
    "NON_ZERO_EXIT": (
        "RUNTIME",
        5,
        "Command failed (exit != 0). Check command syntax and dependencies.",
    ),
    "TIMEOUT": (
        "RUNTIME",
        12,
        "Command timed out. Increase timeout or optimize slow operations.",
    ),
    # Output Quality Issues (VALIDATION)
    "EMPTY_OUTPUT": (
        "VALIDATION",
        3,
        "No meaningful output detected. Verify command produces output.",
    ),
    "LOW_COMPLETENESS": (
        "VALIDATION",
        3,
        "Output incomplete (< 50%). Check for partial failures or missing steps.",
    ),
    "LOW_CLARITY": (
        "VALIDATION",
        3,
        "Output unclear/garbled (< 50%). Check encoding and format.",
    ),
    "BELOW_QUALITY_THRESHOLD": (
        "VALIDATION",
        3,
        "Overall quality < 50%. Review completeness and clarity metrics.",
    ),
    # Data Integrity Issues (INTEGRITY)
    "FORMAT_ERROR": (
        "INTEGRITY",
        4,
        "Invalid JSON/CSV format. Check file syntax and encoding.",
    ),
    "MISSING_FIELD": (
        "INTEGRITY",
        4,
        "Required field missing. Verify schema compliance.",
    ),
    "HASH_MISMATCH": (
        "INTEGRITY",
        4,
        "SHA256 hash mismatch. File may be corrupted or modified.",
    ),
    # Compliance Issues (COMPLIANCE)
    "POLICY_VIOLATION": (
        "COMPLIANCE",
        10,
        "Policy violation detected. Check guardrails and constraints.",
    ),
    "DENYLIST_PATH": (
        "COMPLIANCE",
        10,
        "Path in denylist (output/, .git/, etc.). Use allowed directories.",
    ),
    # I/O Issues (IO)
    "FILE_NOT_FOUND": (
        "IO",
        11,
        "Required file missing. Verify paths and dependencies.",
    ),
    "PERMISSION_DENIED": (
        "IO",
        11,
        "Permission denied. Check file/directory permissions.",
    ),
    # State Issues (STATE)
    "INVALID_STATE": (
        "STATE",
        13,
        "Invalid state transition. Check preconditions and workflow order.",
    ),
    # Error Category-Specific (mapped from semantic evaluator)
    "ERROR_CATEGORY_CONFIG": (
        "CONFIG",
        2,
        "Configuration error detected. Review settings and parameters.",
    ),
    "ERROR_CATEGORY_VALIDATION": (
        "VALIDATION",
        3,
        "Input validation error. Check data format and constraints.",
    ),
    "ERROR_CATEGORY_INTEGRITY": (
        "INTEGRITY",
        4,
        "Data integrity check failed. Verify hashes and schema compliance.",
    ),
    "ERROR_CATEGORY_RUNTIME": (
        "RUNTIME",
        5,
        "Runtime execution error. Check logs for stack traces.",
    ),
    "ERROR_CATEGORY_COMPLIANCE": (
        "COMPLIANCE",
        10,
        "Compliance violation detected. Review audit logs.",
    ),
    "ERROR_CATEGORY_IO": (
        "IO",
        11,
        "I/O operation failed. Check file paths and permissions.",
    ),
    "ERROR_CATEGORY_STATE": (
        "STATE",
        13,
        "State machine error. Review workflow state transitions.",
    ),
}


def categorize_failure(
    reason_codes: list[str],
) -> dict[str, Any]:
    """
    Categorize failure based on reason codes.

    Args:
        reason_codes: List of reason codes from evaluation

    Returns:
        Dictionary with:
        - primary_category: Dominant error category
        - primary_exit_code: Suggested exit code
        - hints: List of actionable hints
        - category_breakdown: Count per category
    """
    if not reason_codes:
        return {
            "primary_category": "UNKNOWN",
            "primary_exit_code": 1,
            "hints": ["No specific failure reason provided."],
            "category_breakdown": {},
        }

    # Collect all categories and hints
    categories: dict[str, int] = {}
    hints: list[str] = []
    exit_codes: list[int] = []

    for code in reason_codes:
        mapping = REASON_CODE_MAPPING.get(code)
        if mapping:
            category, exit_code, hint = mapping
            categories[category] = categories.get(category, 0) + 1
            if hint not in hints:
                hints.append(hint)
            exit_codes.append(exit_code)
        else:
            # Unknown reason code
            categories["UNKNOWN"] = categories.get("UNKNOWN", 0) + 1

    # Determine primary category (most frequent)
    if categories:
        primary_category = max(categories.items(), key=lambda x: x[1])[0]
    else:
        primary_category = "UNKNOWN"

    # Determine primary exit code (most severe)
    # Priority: COMPLIANCE > IO > RUNTIME > INTEGRITY > VALIDATION > CONFIG
    severity_order = {10: 0, 11: 1, 12: 2, 13: 3, 5: 4, 4: 5, 3: 6, 2: 7, 1: 8}
    if exit_codes:
        primary_exit_code = min(exit_codes, key=lambda x: severity_order.get(x, 99))
    else:
        primary_exit_code = 1

    return {
        "primary_category": primary_category,
        "primary_exit_code": primary_exit_code,
        "hints": hints if hints else ["Review logs for detailed error information."],
        "category_breakdown": categories,
    }


def get_hint_for_reason(reason_code: str) -> str:
    """
    Get actionable hint for a single reason code.

    Args:
        reason_code: Reason code string

    Returns:
        Actionable hint string
    """
    mapping = REASON_CODE_MAPPING.get(reason_code)
    if mapping:
        return mapping[2]
    return "Unknown failure reason. Check logs for details."


def get_exit_code_for_category(category: str) -> int:
    """
    Get exit code for error category.

    Args:
        category: Error category (CONFIG, VALIDATION, etc.)

    Returns:
        Exit code integer
    """
    if not ERRORS_AVAILABLE:
        return 1

    category_map = {
        "CONFIG": 2,
        "VALIDATION": 3,
        "INTEGRITY": 4,
        "RUNTIME": 5,
        "COMPLIANCE": 10,
        "IO": 11,
        "TIMEOUT": 12,
        "STATE": 13,
    }
    return category_map.get(category.upper(), 1)


__all__ = [
    "categorize_failure",
    "get_hint_for_reason",
    "get_exit_code_for_category",
    "REASON_CODE_MAPPING",
]
