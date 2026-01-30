"""
Standard Exit Codes for Vo3lk3r Automation Orchestrator.

Reference: docs/LOGGING_SPEC.md
"""

from enum import IntEnum


class ExitCode(IntEnum):
    """Standard exit codes for vo3lkr automation.

    Follows Unix conventions:
    - 0: Success
    - 1: General error (non-specific)
    - 2: Misuse of shell command / Configuration error
    - 3-5: Reserved for specific error categories
    - 10: Compliance/Policy Violation
    - 100-127: Custom application errors
    """

    SUCCESS = 0
    GENERAL_ERROR = 1
    CONFIG_ERROR = 2
    VALIDATION_ERROR = 3
    INTEGRITY_ERROR = 4
    RUNTIME_ERROR = 5
    COMPLIANCE_ERROR = 10
    IO_ERROR = 11
    STATE_ERROR = 8
    TIMEOUT_ERROR = 12
    LLM_ERROR = 14
    UNKNOWN_ERROR = 127
