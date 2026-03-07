"""
Semantic Quality Evaluator for vo3lkr automation framework.

Evaluates the semantic quality of automation outputs using Claude Sonnet 4.

Metrics:
1. Output Completeness (60%): Did the automation produce meaningful results?
2. Output Clarity (40%): Are results readable, structured, understandable?

Requirements:
- AZURE_OPENAI_ENDPOINT environment variable
- AZURE_OPENAI_API_KEY environment variable
- Deployment name: "claude-sonnet-4"
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any

from src.semantic_cache import SemanticCache

try:
    from eval.evaluators.cost_governance import CostGovernanceEvaluator
except ImportError:
    # Fallback for relative import or if module not found (e.g. during simple tests)
    CostGovernanceEvaluator = None

logger = logging.getLogger(__name__)

# Import error categories for enhanced evaluation
try:
    from src.errors import ErrorCategory

    ERRORS_AVAILABLE = True
except ImportError:
    ERRORS_AVAILABLE = False
    ErrorCategory = None


class SemanticQualityEvaluator:
    """
    Evaluates output quality using Claude Sonnet 4 semantic analysis.

    Integration with azure-ai-evaluation framework:
    - Takes: query_id, exit_code, status, command_type, output_sample
    - Returns: {"result": {"pass|partial|fail": 0/1, "score": 0-1}}
    """

    def __init__(self):
        """Initialize Azure OpenAI client for semantic evaluation."""
        self.client = None
        self.deployment_name = os.getenv("AZURE_OPENAI_DEPLOYMENT", "claude-sonnet-4")
        self.api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2024-08-01-preview")

        # Initialize Cache
        try:
            self.cache = SemanticCache()
        except Exception as e:
            logger.warning(f"Failed to initialize SemanticCache: {e}")
            self.cache = None

        # Initialize Cost Governance
        if CostGovernanceEvaluator:
            self.cost_governance = CostGovernanceEvaluator()
        else:
            self.cost_governance = None

        self._init_client()

    def _init_client(self) -> None:
        """Initialize Azure OpenAI client if credentials are available."""
        try:
            endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
            api_key = os.getenv("AZURE_OPENAI_API_KEY")

            if not endpoint or not api_key:
                logger.warning(
                    "AZURE_OPENAI_ENDPOINT or AZURE_OPENAI_API_KEY not set. "
                    "Semantic evaluator will use fallback mode (code-based scoring)."
                )
                self.client = None
                return

            from azure.ai.openai import AzureOpenAI

            self.client = AzureOpenAI(
                endpoint=endpoint,
                api_key=api_key,
                api_version=self.api_version,
            )
            logger.info(f"✓ Azure OpenAI client initialized (deployment: {self.deployment_name})")
        except ImportError:
            logger.warning("azure-ai-openai not installed. Install with: pip install azure-ai-openai")
            self.client = None
        except Exception as e:
            logger.warning(f"Failed to initialize Azure OpenAI client: {e}. Using fallback mode.")
            self.client = None

    def _score_with_claude(
        self,
        query_id: str,
        command_type: str,
        exit_code: int,
        status: str,
        output_sample: str | None,
        expected_exit_code: int | None = None,
    ) -> dict[str, Any]:
        """
        Score using Claude Sonnet 4 semantic analysis.

        Args:
            query_id: Unique query identifier
            command_type: Type of command (verify, autopilot, audit, etc.)
            exit_code: Exit code from execution
            status: Status string (success, partial, failed)
            output_sample: Sample output text to analyze

        Returns:
            Scoring result with completeness and clarity scores
        """
        # Truncate output to prevent token explosion
        max_output_chars = 2000
        output_sample = (output_sample or "").strip()
        if len(output_sample) > max_output_chars:
            output_sample = output_sample[:max_output_chars] + "... (truncated)"

        # Check Cache
        if self.cache:
            cache_key = self.cache.generate_key(command_type, exit_code, status, output_sample)
            cached_result = self.cache.get(cache_key)
            if cached_result:
                logger.info(f"✓ Cache Hit for {query_id}")
                return cached_result

        if not self.client:
            return self._score_fallback(exit_code, status, output_sample, expected_exit_code)

        try:
            prompt = self._build_evaluation_prompt(command_type, exit_code, status, output_sample)

            response = self.client.chat.completions.create(
                model=self.deployment_name,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a quality evaluator for automation outputs. "
                            "Respond with JSON only: "
                            '{"completeness": 0-100, "clarity": 0-100, "reason": "brief reason"}'
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
                max_tokens=200,
            )

            # Log Token Usage
            if hasattr(response, "usage"):
                usage = response.usage
                logger.info(
                    f"Token Usage [{query_id}]: "
                    f"Input={usage.prompt_tokens}, Output={usage.completion_tokens}, Total={usage.total_tokens}"
                )

            # Parse model response defensively (JSON, fenced JSON, or wrapped text).
            response_text = response.choices[0].message.content.strip()
            result = self._parse_model_response_json(response_text)

            completeness = self._clamp01(float(result.get("completeness", 0)) / 100.0)
            clarity = self._clamp01(float(result.get("clarity", 0)) / 100.0)

            # Weighted score: 60% completeness + 40% clarity
            score = (completeness * 0.6) + (clarity * 0.4)

            final_result = {
                "completeness": completeness,
                "clarity": clarity,
                "overall_score": score,
                "reason": result.get("reason", ""),
            }

            # Store in Cache
            if self.cache:
                self.cache.put(cache_key, final_result)

            return final_result

        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse Claude response: {e}. Using fallback.")
            return self._score_fallback(exit_code, status, output_sample, expected_exit_code)
        except Exception as e:
            logger.warning(f"Claude evaluation failed: {e}. Using fallback.")
            return self._score_fallback(exit_code, status, output_sample, expected_exit_code)

    @staticmethod
    def _clamp01(value: float) -> float:
        """Clamp numeric score to [0.0, 1.0] range."""
        return max(0.0, min(1.0, value))

    def _parse_model_response_json(self, response_text: str) -> dict[str, Any]:
        """
        Parse model JSON response robustly.

        Supports plain JSON, fenced JSON blocks, and text-wrapped JSON objects.
        """
        text = (response_text or "").strip()
        if not text:
            raise json.JSONDecodeError("empty response", response_text, 0)

        if text.startswith("```"):
            lines = text.splitlines()
            # Drop leading/trailing fences if present
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            text = "\n".join(lines).strip()

        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            start = text.find("{")
            end = text.rfind("}")
            if start == -1 or end == -1 or end <= start:
                raise
            parsed = json.loads(text[start : end + 1])

        if not isinstance(parsed, dict):
            raise json.JSONDecodeError("model response is not JSON object", response_text, 0)
        return parsed

    def _build_evaluation_prompt(
        self,
        command_type: str,
        exit_code: int,
        status: str,
        output_sample: str | None,
    ) -> str:
        """Build prompt for Claude to evaluate output quality."""
        output_text = output_sample or "(no output)"

        return f"""Evaluate the quality of this automation output:

Command Type: {command_type}
Exit Code: {exit_code}
Status: {status}
Output Sample:
{output_text}

Answer these questions:
1. Is the output complete for the command type? (0-100: 0=missing, 100=perfect)
2. Is the output clear and understandable? (0-100: 0=garbled, 100=pristine)

Respond with JSON:
{{"completeness": <score>, "clarity": <score>, "reason": "<one sentence>"}}"""

    def _score_fallback(self, exit_code: int, status: str, output_sample: str | None, expected_exit_code: int | None = None) -> dict[str, Any]:
        """
        Fallback scoring (code-based) when Claude is unavailable.

        Heuristics:
        - Success (exit_code=0) + non-empty output → high score
        - Exit code matches expected (correct error handling) → high score
        - Non-zero exit but output present → medium-high score (error was reported)
        - Partial status → medium score
        - Failure with no output → low-medium score
        """
        has_output = bool(output_sample and len(output_sample.strip()) > 10)

        # If exit code matches expected, the automation behaved correctly
        exit_matches_expected = expected_exit_code is not None and exit_code == expected_exit_code

        if exit_code == 0 or exit_matches_expected:
            completeness = 0.9 if has_output else 0.6
            clarity = 0.85 if has_output else 0.5
        elif has_output:
            # Non-zero exit but output present → error was detected and reported
            completeness = 0.75
            clarity = 0.80
        elif status == "partial":
            completeness = 0.6
            clarity = 0.65
        else:
            completeness = 0.5
            clarity = 0.5

        score = (completeness * 0.6) + (clarity * 0.4)

        return {
            "completeness": completeness,
            "clarity": clarity,
            "overall_score": score,
            "reason": "Fallback scoring (Claude unavailable)",
        }

    def _apply_error_category_scoring(
        self,
        scores: dict[str, Any],
        error_category: str,
        exit_code: int,
    ) -> dict[str, Any]:
        """
        Apply error category-aware scoring adjustments.

        Error categories indicate the type of failure:
        - CONFIG: Configuration issues → clarity penalty (user config error)
        - VALIDATION: Input validation → completeness penalty (bad input)
        - INTEGRITY: Data integrity → clarity bonus (validation passed)
        - RUNTIME: Execution issues → completeness penalty (partial execution)
        - COMPLIANCE: Policy violations → clarity bonus (clear violation)
        - IO: File/resource issues → completeness penalty (resource unavailable)
        - STATE: State machine errors → completeness penalty (bad state)

        Args:
            scores: Original scores dict
            error_category: Error category string
            exit_code: Original exit code

        Returns:
            Adjusted scores dict
        """
        if exit_code == 0:
            # Success case: no penalty for error categories
            return scores

        completeness = scores.get("completeness", 0.0)
        clarity = scores.get("clarity", 0.0)

        # Apply category-specific adjustments
        category_upper = error_category.upper()

        if category_upper == "CONFIG":
            # Configuration errors: clarity penalty (bad config)
            clarity = max(0.0, clarity - 0.15)
        elif category_upper == "VALIDATION":
            # Validation errors: completeness penalty (bad input)
            completeness = max(0.0, completeness - 0.20)
        elif category_upper == "INTEGRITY":
            # Integrity checks passed: slight clarity bonus
            clarity = min(1.0, clarity + 0.10)
        elif category_upper == "RUNTIME":
            # Runtime errors: completeness penalty (partial execution)
            completeness = max(0.0, completeness - 0.25)
        elif category_upper == "COMPLIANCE":
            # Compliance violations: clarity bonus (explicit violation)
            clarity = min(1.0, clarity + 0.10)
        elif category_upper == "IO":
            # I/O errors: completeness penalty (missing resources)
            completeness = max(0.0, completeness - 0.30)
        elif category_upper == "STATE":
            # State errors: completeness penalty (bad state transition)
            completeness = max(0.0, completeness - 0.20)

        # Recalculate overall score with adjusted components
        overall_score = (completeness * 0.6) + (clarity * 0.4)

        scores["completeness"] = completeness
        scores["clarity"] = clarity
        scores["overall_score"] = overall_score
        scores["reason"] = f"{scores.get('reason', '')} [adjusted for {category_upper}]"

        return scores

    def __call__(
        self,
        query_id: str,
        exit_code: int,
        status: str,
        command_type: str | None = None,
        output_sample: str | None = None,
        error_category: str | None = None,
        expected_exit_code: int | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """
        Evaluate output quality with optional error category context.

        Args:
            query_id: Unique identifier for the query
            exit_code: Command exit code (0=success)
            status: Status string (success/partial/failed)
            command_type: Type of automation command (auto-extracted if not provided)
            output_sample: Sample of output text
            error_category: Error category (CONFIG, VALIDATION, INTEGRITY, etc.) for enhanced scoring
            expected_exit_code: Expected exit code; when exit_code matches this, output is high quality
            **kwargs: Additional parameters (ignored)

        Returns:
            Result dictionary with status and score
        """
        # Type validation
        try:
            exit_code = int(exit_code)
        except (ValueError, TypeError):
            exit_code = 1

        try:
            expected_exit_code = int(expected_exit_code) if expected_exit_code is not None else None
        except (ValueError, TypeError):
            expected_exit_code = None

        status = str(status or "unknown").strip().lower()

        # Extract command_type from query_id if not provided
        # Format: verify_001, autopilot_002, audit_001, etc.
        if not command_type:
            parts = str(query_id).split("_")
            command_type = parts[0] if parts else "unknown"
        else:
            command_type = str(command_type or "unknown").strip()

        output_sample = str(output_sample or "").strip() if output_sample else None

        # Parse error category if provided
        error_category_str = str(error_category or "").strip() if error_category else None

        # Get scores (pass expected_exit_code for fallback matching)
        scores = self._score_with_claude(query_id, command_type, exit_code, status, output_sample, expected_exit_code)

        # Apply error category boost/penalty if available
        if error_category_str and ERRORS_AVAILABLE:
            scores = self._apply_error_category_scoring(scores, error_category_str, exit_code)

        # Determine pass/partial/fail based on overall score
        overall_score = scores.get("overall_score", 0.0)

        if overall_score >= 0.65:
            status_result = "pass"
        elif overall_score >= 0.4:
            status_result = "partial"
        else:
            status_result = "fail"

        # Return result in format expected by evaluate() API
        # NOTE: Must return flattened structure, not nested "result" key
        return {
            "status": status_result,
            "score": overall_score,
            "completeness": scores.get("completeness", 0.0),
            "clarity": scores.get("clarity", 0.0),
            "reason": scores.get("reason", ""),
            "error_category": error_category_str or "none",
        }


__all__ = ["SemanticQualityEvaluator"]
