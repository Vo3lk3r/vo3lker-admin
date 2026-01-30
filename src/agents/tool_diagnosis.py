"""
Autonomous Tool Diagnosis Agent for Vo3lk3r.

Responsible for analyzing tool execution failures, diagnosing MCP server issues,
and suggesting remediation steps for broken tool workflows.
"""

import json
from datetime import datetime, timezone
from typing import Any

from src.agents.base import Agent
from src.errors import ErrorCategory, ExitCode
from src.llm_client import LLMClient
from src.prompts import render
from src.tracing import trace_operation


class AutonomousToolDiagnosisAgent(Agent):
    """
    Agent that diagnoses tool and MCP server failures.

    Capabilities:
    - Tool call error analysis
    - MCP health diagnostics
    - Schema validation checks
    - Remediation suggestion
    """

    DEFAULT_CAPABILITIES = ["tool_diagnosis", "mcp_governance", "error_analysis", "self_healing"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.llm = LLMClient()

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        self.logger.info("AutonomousToolDiagnosisAgent executing diagnosis")

        error_context = input_data.get("error_context", {})
        tool_name = input_data.get("tool_name", "unknown")
        last_error = input_data.get("last_error", "")

        diagnosis_report = {
            "tool": tool_name,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "status": "diagnosing",
            "findings": [],
            "remediation": None,
        }

        with trace_operation("tool_diagnosis", {"tool": tool_name}):
            # 1. Analyze Error String for common patterns
            patterns = {
                "connection": ["refused", "timeout", "unavailable", "disconnected"],
                "validation": ["invalid", "schema", "required", "typeerror"],
                "permission": ["denied", "forbidden", "unauthorized"],
                "config": ["missing", "not found", "environment"],
            }

            error_str = str(last_error).lower()
            detected_categories = []
            for cat, keywords in patterns.items():
                if any(kw in error_str for kw in keywords):
                    detected_categories.append(cat)

            diagnosis_report["detected_categories"] = detected_categories

            # 2. LLM Analysis
            if self.llm.is_available():
                try:
                    prompt_id = "tool_diagnosis_analysis"
                    # We might need to define this prompt in src/prompts/ if it doesn't exist
                    # For now, we'll use a direct prompt if render fails or just assume it exists
                    try:
                        hydrated_prompt = render(
                            prompt_id,
                            tool_name=tool_name,
                            error=str(last_error),
                            context=json.dumps(error_context, indent=2),
                        )
                    except Exception:
                        hydrated_prompt = render(
                            "tool_diagnosis_fallback",
                            tool_name=tool_name,
                            error=str(last_error),
                            context=json.dumps(error_context),
                        )

                    response = await self.llm.generate_async(
                        system_prompt=render("tool_diagnosis_system"), user_prompt=hydrated_prompt, max_tokens=500
                    )

                    llm_analysis = response["content"]
                    diagnosis_report["llm_analysis"] = llm_analysis

                    # Heuristic fix extraction
                    if "FIX:" in llm_analysis:
                        diagnosis_report["remediation"] = llm_analysis.split("FIX:")[1].strip()
                    elif "SUGGESTION:" in llm_analysis:
                        diagnosis_report["remediation"] = llm_analysis.split("SUGGESTION:")[1].strip()

                except Exception as e:
                    self.logger.error("LLM diagnosis failed", error=str(e))
                    diagnosis_report["findings"].append(f"LLM analysis failed: {e}")

            # 3. Formulate Exit Code & Category
            category = ErrorCategory.RUNTIME
            exit_code = ExitCode.RUNTIME_ERROR

            if "validation" in detected_categories:
                category = ErrorCategory.VALIDATION
                exit_code = ExitCode.VALIDATION_ERROR
            elif "connection" in detected_categories or "config" in detected_categories:
                category = ErrorCategory.CONFIG
                exit_code = ExitCode.CONFIG_ERROR
            elif "permission" in detected_categories:
                category = ErrorCategory.COMPLIANCE
                exit_code = ExitCode.COMPLIANCE_ERROR

            diagnosis_report["suggested_category"] = category.name
            diagnosis_report["suggested_exit_code"] = int(exit_code)
            diagnosis_report["status"] = "completed"

        return diagnosis_report


# Singleton
_diagnosis_agent = None


def get_tool_diagnosis_agent() -> AutonomousToolDiagnosisAgent:
    global _diagnosis_agent
    if _diagnosis_agent is None:
        from src.agents.base import AgentConfig

        config = AgentConfig(name="tool_diagnosis_agent", agent_type="TOOL_DIAGNOSTICIAN")
        _diagnosis_agent = AutonomousToolDiagnosisAgent(config)
    return _diagnosis_agent
