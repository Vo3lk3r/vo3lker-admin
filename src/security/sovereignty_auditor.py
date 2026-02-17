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
        provider_norm = str(provider or "").strip().lower()
        allowed_providers = self.policy.get(data_sensitivity, [])

        is_allowed = "*" in allowed_providers or provider_norm in allowed_providers

        if not is_allowed:
            logger.error(
                "sovereignty_violation",
                agent=str(agent_name),
                provider=provider_norm,
                level=data_sensitivity.name,
            )
            if self.strict_mode:
                return False

        return True

    def audit_workflow(self, workflow_data: dict[str, Any]) -> list[dict[str, Any]]:
        """
        Performs a pre-flight audit of an entire workflow.
        """
        violations = []
        steps = workflow_data.get("steps", []) if isinstance(workflow_data, dict) else []
        if not isinstance(steps, list):
            return []
        for step in steps:
            if not isinstance(step, dict):
                continue
            step_id = str(step.get("id", "unknown_step"))
            sensitivity = self._parse_sensitivity(step.get("sensitivity", "INTERNAL"))
            provider = str(step.get("provider", "openai")).strip().lower()  # Default

            if not self.validate_step(step_id, provider, sensitivity):
                violations.append(
                    {"step_id": step_id, "violation": f"Provider '{provider}' not allowed for {sensitivity.name}"}
                )

        return violations

    @staticmethod
    def _parse_sensitivity(value: Any) -> SensitivityLevel:
        if isinstance(value, SensitivityLevel):
            return value
        text = str(value or "INTERNAL").strip().upper()
        return SensitivityLevel.__members__.get(text, SensitivityLevel.INTERNAL)


# Global instance
sovereignty_auditor = SovereigntyAuditor()
