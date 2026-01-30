from enum import Enum
from typing import Any

import structlog

logger = structlog.get_logger(__name__)


class SensitivityLevel(Enum):
    PUBLIC = 1
    INTERNAL = 2
    CONFIDENTIAL = 3
    RESTRICTED = 4  # Local only


class SovereigntyAuditor:
    """
    Audits workflow execution for data sovereignty compliance.
    Ensures that sensitive data is only processed by authorized providers (e.g., local LLMs).
    """

    def __init__(self, strict_mode: bool = True):
        self.strict_mode = strict_mode
        self.policy = {
            SensitivityLevel.RESTRICTED: ["local_llm", "ollama", "vllm"],
            SensitivityLevel.CONFIDENTIAL: ["local_llm", "ollama", "vllm", "azure_openai"],
            SensitivityLevel.INTERNAL: ["local_llm", "ollama", "vllm", "azure_openai", "openai"],
            SensitivityLevel.PUBLIC: ["*"],
        }

    def validate_step(self, agent_name: str, provider: str, data_sensitivity: SensitivityLevel) -> bool:
        """
        Validates if a specific provider is allowed for the given sensitivity level.
        """
        allowed_providers = self.policy.get(data_sensitivity, [])

        is_allowed = "*" in allowed_providers or provider in allowed_providers

        if not is_allowed:
            msg = f"SOVEREIGNTY VIOLATION: Agent {agent_name} attempts to use provider '{provider}' for {data_sensitivity.name} data."
            logger.error("sovereignty_violation", agent=agent_name, provider=provider, level=data_sensitivity.name)
            if self.strict_mode:
                return False

        return True

    def audit_workflow(self, workflow_data: dict[str, Any]) -> list[dict[str, Any]]:
        """
        Performs a pre-flight audit of an entire workflow.
        """
        violations = []
        for step in workflow_data.get("steps", []):
            sensitivity = SensitivityLevel[step.get("sensitivity", "INTERNAL")]
            provider = step.get("provider", "openai")  # Default

            if not self.validate_step(step["id"], provider, sensitivity):
                violations.append(
                    {"step_id": step["id"], "violation": f"Provider '{provider}' not allowed for {sensitivity.name}"}
                )

        return violations


# Global instance
sovereignty_auditor = SovereigntyAuditor()
