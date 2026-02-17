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

from src.llm_client import LLMClient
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
        self.llm = LLMClient()
        self.deployment_name = self.llm.deployment_name  # Mirror for compatibility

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

    async def _score_with_claude_async(
        self,
        query_id: str,
        command_type: str,
        exit_code: int,
        status: str,
        output_sample: str | None,
        custom_template: str | None = None,
        on_feedback: callable | None = None,
    ) -> dict[str, Any]:
        """
        Async version of score_with_claude.
        """
        # Truncate output to prevent token explosion
        max_output_chars = 2000
        output_sample = (output_sample or "").strip()
        if len(output_sample) > max_output_chars:
            output_sample = output_sample[:max_output_chars] + "... (truncated)"

        # Check Cache
        if self.cache and not custom_template:
            cache_key = self.cache.generate_key(command_type, exit_code, status, output_sample)
            cached_result = self.cache.get(cache_key)
            if cached_result:
                logger.info(f"✓ Cache Hit for {query_id}")
                if on_feedback:
                    on_feedback(cached_result)
                return cached_result

        if not self.llm.is_available():
            result = self._score_fallback(exit_code, status, output_sample)
            if on_feedback:
                on_feedback(result)
            return result

        try:
            if custom_template:
                prompt = custom_template.format(
                    command_type=command_type,
                    exit_code=exit_code,
                    status=status,
                    output_sample=output_sample,
                )
            else:
                prompt = self._build_evaluation_prompt(command_type, exit_code, status, output_sample)

            max_retries = self.cost_governance.max_retries if self.cost_governance else 3
            base_delay = self.cost_governance.retry_base_delay if self.cost_governance else 1.0

            system_prompt = (
                "You are a quality evaluator for automation outputs. "
                "Evaluate for completeness (does it have the expected info for the command?) "
                "and clarity (is it well-structured and readable?). "
                "A Pass (>=75%) requires a clear summary of what happened. "
                "A Partial (>=50%) is for outputs that indicate status but lack context. "
                "Respond with JSON only: "
                '{"completeness": 0-100, "clarity": 0-100, "reason": "brief reason"}'
            )

            response_data = await self.llm.generate_async(
                system_prompt=system_prompt,
                user_prompt=prompt,
                temperature=0.1,
                max_tokens=150,
                retries=max_retries,
                base_delay=base_delay,
                json_mode=True,
            )

            # Log Token Usage
            usage = response_data["usage"]
            logger.info(
                f"Token Usage [{query_id}]: "
                f"Input={usage['prompt_tokens']}, Output={usage['completion_tokens']}, Total={usage['total_tokens']}"
            )

            # Check Cost Governance
            governance_violations = []
            if self.cost_governance:
                gov_result = self.cost_governance(query_id, token_usage=usage)
                if gov_result["status"] != "pass":
                    governance_violations = gov_result["violations"]

            final_result = self._parse_claude_response(response_data["content"], governance_violations)

            # Save to Cache
            if self.cache and not custom_template:
                cache_key = self.cache.generate_key(command_type, exit_code, status, output_sample)
                self.cache.put(cache_key, final_result)

            if on_feedback:
                on_feedback(final_result)

            return final_result

        except Exception as e:
            logger.warning(f"Semantic evaluation failed: {e}. Falling back to heuristic.")
            result = self._score_fallback(exit_code, status, output_sample)
            if on_feedback:
                on_feedback(result)
            return result

    def _score_with_claude(
        self,
        query_id: str,
        command_type: str,
        exit_code: int,
        status: str,
        output_sample: str | None,
        custom_template: str | None = None,
        on_feedback: callable | None = None,
    ) -> dict[str, Any]:
        """
        Score using Claude Sonnet 4 semantic analysis (Sync version).
        """
        # Truncate output to prevent token explosion
        max_output_chars = 2000
        output_sample = (output_sample or "").strip()
        if len(output_sample) > max_output_chars:
            output_sample = output_sample[:max_output_chars] + "... (truncated)"

        # Check Cache
        if self.cache and not custom_template:
            cache_key = self.cache.generate_key(command_type, exit_code, status, output_sample)
            cached_result = self.cache.get(cache_key)
            if cached_result:
                logger.info(f"✓ Cache Hit for {query_id}")
                if on_feedback:
                    on_feedback(cached_result)
                return cached_result

        if not self.llm.is_available():
            result = self._score_fallback(exit_code, status, output_sample)
            if on_feedback:
                on_feedback(result)
            return result

        try:
            if custom_template:
                prompt = custom_template.format(
                    command_type=command_type,
                    exit_code=exit_code,
                    status=status,
                    output_sample=output_sample,
                )
            else:
                prompt = self._build_evaluation_prompt(command_type, exit_code, status, output_sample)

            max_retries = self.cost_governance.max_retries if self.cost_governance else 3
            base_delay = self.cost_governance.retry_base_delay if self.cost_governance else 1.0

            system_prompt = (
                "You are a quality evaluator for automation outputs. "
                "Evaluate for completeness (does it have the expected info for the command?) "
                "and clarity (is it well-structured and readable?). "
                "A Pass (>=75%) requires a clear summary of what happened. "
                "A Partial (>=50%) is for outputs that indicate status but lack context. "
                "Respond with JSON only: "
                '{"completeness": 0-100, "clarity": 0-100, "reason": "brief reason"}'
            )

            response_data = self.llm.generate_sync(
                system_prompt=system_prompt,
                user_prompt=prompt,
                temperature=0.1,
                max_tokens=150,
                retries=max_retries,
                base_delay=base_delay,
                json_mode=True,
            )

            # Log Token Usage
            usage = response_data["usage"]
            logger.info(
                f"Token Usage [{query_id}]: "
                f"Input={usage['prompt_tokens']}, Output={usage['completion_tokens']}, Total={usage['total_tokens']}"
            )

            # Check Cost Governance
            governance_violations = []
            if self.cost_governance:
                gov_result = self.cost_governance(query_id, token_usage=usage)
                if gov_result["status"] != "pass":
                    governance_violations = gov_result["violations"]

            final_result = self._parse_claude_response(response_data["content"], governance_violations)

            # Save to Cache
            if self.cache and not custom_template:
                cache_key = self.cache.generate_key(command_type, exit_code, status, output_sample)
                self.cache.put(cache_key, final_result)

            if on_feedback:
                on_feedback(final_result)

            return final_result

        except Exception as e:
            logger.warning(f"Semantic evaluation failed: {e}. Falling back to heuristic.")
            result = self._score_fallback(exit_code, status, output_sample)
            if on_feedback:
                on_feedback(result)
            return result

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

Guidelines:
1. SUCCESS (Exit Code 0):
   - High Completeness (80-100) if it confirms the specific goal was met and lists major steps/verifications.
   - Standard Completeness (70-79) if it indicates success but is very brief (e.g., "Setup check passed").
   - Low Completeness (<70) if it's ambiguous or missing the main result.
   - Clarity: Penalize if output is just a raw dump without structure.

2. FAILURE (Exit Code != 0):
   - High Completeness (80-100) if it identifies the error category and provides the specific reason.
   - Standard Completeness (70-79) if it just says "failed" with a generic error.
   - Clarity: High if the error is easy to find in the text.

Scoring Note: A total weighted score of 75% or higher is a PASS. 50-74% is PARTIAL.
If the output is clear and indicates success, it should ideally reach 75% unless it's completely devoid of context.

Answer these questions:
1. Is the output complete for the command type and its success/failure state? (0-100)
2. Is the output clear and understandable? (0-100)

Respond with JSON only:
{{"completeness": <score>, "clarity": <score>, "reason": "<one sentence>"}}"""

    def _parse_claude_response(self, response_text: str, governance_violations: list[str]) -> dict[str, Any]:
        """Parse JSON response from Claude."""
        try:
            result = json.loads(response_text)

            completeness = int(result.get("completeness", 0)) / 100.0
            clarity = int(result.get("clarity", 0)) / 100.0

            # Weighted score: 60% completeness + 40% clarity
            score = (completeness * 0.6) + (clarity * 0.4)

            final_result = {
                "completeness": completeness,
                "clarity": clarity,
                "overall_score": score,
                "reason": result.get("reason", ""),
            }

            if governance_violations:
                final_result["governance_violations"] = governance_violations

            return final_result
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse Claude response: {e}")
            raise

    def _score_fallback(self, exit_code: int, status: str, output_sample: str | None) -> dict[str, Any]:
        """
        Fallback scoring (code-based) when Claude is unavailable.

        Heuristics:
        - Success (exit_code=0) + non-empty output → high score
        - Partial status → medium score
        - Failure (exit_code!=0) → low score
        """
        has_output = bool(output_sample and len(output_sample.strip()) > 10)

        if exit_code == 0:
            completeness = 0.9 if has_output else 0.6
            clarity = 0.85 if has_output else 0.5
        elif status == "partial":
            completeness = 0.6
            clarity = 0.65
        else:
            # For failures, distinguish between meaningful error details and generic messages.
            normalized = (output_sample or "").strip().lower()
            if not normalized:
                completeness = 0.2
                clarity = 0.3
            else:
                generic_phrases = (
                    "error occurred",
                    "an error occurred",
                    "unknown error",
                    "something went wrong",
                    "failed",
                    "failure",
                )
                detail_markers = (
                    ":",
                    "exception",
                    "traceback",
                    "timeout",
                    "connection",
                    "refused",
                    "denied",
                    "not found",
                    "missing",
                    "invalid",
                    "permission",
                    "no such",
                    "errno",
                    "http",
                    "status code",
                    "could not",
                    "cannot",
                    "unable",
                )
                has_detail = any(marker in normalized for marker in detail_markers) or len(normalized) >= 40
                is_generic = any(phrase in normalized for phrase in generic_phrases)

                if has_detail:
                    completeness = 0.75
                    clarity = 0.8
                elif is_generic:
                    completeness = 0.6
                    clarity = 0.7
                else:
                    completeness = 0.6
                    clarity = 0.7

        # Weighted score: 60% completeness + 40% clarity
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
            # Completeness is also better because stopping IS the correct action
            clarity = min(1.0, clarity + 0.20)
            completeness = max(completeness, 0.5)
        elif category_upper == "IO":
            # I/O errors: completeness penalty (missing resources)
            completeness = max(0.0, completeness - 0.30)
        elif category_upper == "STATE":
            # State errors: completeness penalty (bad state transition)
            completeness = max(0.0, completeness - 0.20)

        # Recalculate overall score with adjusted components (60/40)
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
        use_async: bool = False,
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
            use_async: Whether to use async generate
            **kwargs: Additional parameters (ignored)

        Returns:
            Result dictionary with status and score
        """
        # Type validation
        try:
            exit_code = int(exit_code)
        except (ValueError, TypeError):
            exit_code = 1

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

        # Get scores
        if use_async:
            # We can't await in __call__ if it's not async.
            # But the orchestrator/run_evaluators might call it.
            # Let's check if we should make __call__ async or provide a separate method.
            # For now, let's assume we need an async version of __call__.
            raise RuntimeError("Async evaluation requires calling evaluate_async()")

        scores = self._score_with_claude(query_id, command_type, exit_code, status, output_sample)

        # Apply error category boost/penalty if available
        if error_category_str and ERRORS_AVAILABLE:
            scores = self._apply_error_category_scoring(scores, error_category_str, exit_code)

        # Determine pass/partial/fail based on overall score
        overall_score = scores.get("overall_score", 0.0)

        if overall_score >= 0.70:
            status_result = "pass"
        elif overall_score >= 0.45:
            status_result = "partial"
        else:
            status_result = "fail"

        # Return result in format expected by evaluate() API
        # NOTE: Must return flattened structure, not nested "result" key
        result = {
            "status": status_result,
            "score": overall_score,
            "completeness": scores.get("completeness", 0.0),
            "clarity": scores.get("clarity", 0.0),
            "reason": scores.get("reason", ""),
            "error_category": error_category_str or "none",
        }

        if kwargs.get("submit_to_mesh") or os.getenv("VO3LK3R_SUBMIT_TO_MESH") == "1":
            try:
                import asyncio

                from src.governance.eval_mesh import get_eval_mesh

                mesh = get_eval_mesh()
                agent = kwargs.get("target_agent") or command_type

                coro = mesh.submit_evaluation(
                    target_agent=agent,
                    evaluator_agent="SemanticQualityEvaluator",
                    score=overall_score,
                    feedback=result["reason"],
                    context={
                        "query_id": query_id,
                        "completeness": result["completeness"],
                        "clarity": result["clarity"],
                    },
                )

                try:
                    loop = asyncio.get_running_loop()
                    if loop.is_running():
                        loop.create_task(coro)
                    else:
                        asyncio.run(coro)
                except RuntimeError:
                    asyncio.run(coro)
            except Exception as e:
                logger.warning(f"Failed to submit evaluation to mesh: {e}")

        return result

    async def evaluate_async(
        self,
        query_id: str,
        exit_code: int,
        status: str,
        command_type: str | None = None,
        output_sample: str | None = None,
        error_category: str | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Async version of __call__."""
        # Type validation
        try:
            exit_code = int(exit_code)
        except (ValueError, TypeError):
            exit_code = 1

        status = str(status or "unknown").strip().lower()

        if not command_type:
            parts = str(query_id).split("_")
            command_type = parts[0] if parts else "unknown"
        else:
            command_type = str(command_type or "unknown").strip()

        output_sample = str(output_sample or "").strip() if output_sample else None
        error_category_str = str(error_category or "").strip() if error_category else None

        # Get scores (using async version)
        scores = await self._score_with_claude_async(query_id, command_type, exit_code, status, output_sample)

        if error_category_str and ERRORS_AVAILABLE:
            scores = self._apply_error_category_scoring(scores, error_category_str, exit_code)

        overall_score = scores.get("overall_score", 0.0)

        if overall_score >= 0.70:
            status_result = "pass"
        elif overall_score >= 0.45:
            status_result = "partial"
        else:
            status_result = "fail"

        result = {
            "status": status_result,
            "score": overall_score,
            "completeness": scores.get("completeness", 0.0),
            "clarity": scores.get("clarity", 0.0),
            "reason": scores.get("reason", ""),
            "error_category": error_category_str or "none",
        }

        if kwargs.get("submit_to_mesh"):
            try:
                from src.governance.eval_mesh import get_eval_mesh

                mesh = get_eval_mesh()

                # Determine target agent
                agent = kwargs.get("target_agent") or command_type

                await mesh.submit_evaluation(
                    target_agent=agent,
                    evaluator_agent="SemanticQualityEvaluator",
                    score=overall_score,
                    feedback=result["reason"],
                    context={
                        "query_id": query_id,
                        "completeness": result["completeness"],
                        "clarity": result["clarity"],
                    },
                )
            except Exception as e:
                logger.warning(f"Failed to submit evaluation to mesh: {e}")

        return result


__all__ = ["SemanticQualityEvaluator"]
