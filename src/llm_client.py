"""
Shared LLM Client for Vo3lk3r.

Provides a unified interface for Azure OpenAI (Claude Sonnet 4)
with built-in error handling, retry logic, and cost governance integration.
"""

from __future__ import annotations

import asyncio
import json
import logging
import random
import time
from contextvars import ContextVar
from typing import Any

from opentelemetry import trace

from src.config import settings
from src.tracing import trace_operation

logger = logging.getLogger(__name__)

# Context variable to track token usage within a request/agent execution
token_usage_var: ContextVar[dict[str, int]] = ContextVar(
    "token_usage", default={"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
)

# Try to import OpenAI from openai package
try:
    from openai import AsyncAzureOpenAI, AsyncOpenAI, AzureOpenAI, OpenAI

    OPENAI_AVAILABLE = True
    AZURE_AVAILABLE = True  # Keep for backward compatibility with tests
except ImportError:
    OPENAI_AVAILABLE = False
    AZURE_AVAILABLE = False


class LLMClient:
    """
    Unified LLM Client wrapper.

    Usage:
        client = LLMClient()
        response = await client.generate_async(
            system_prompt="You are...",
            user_prompt="Hello",
            max_tokens=200
        )
    """

    def __init__(self):
        self.client = None
        self.async_client = None
        self.deployment_name = settings.azure_openai_deployment or "claude-sonnet-4"
        self.api_version = settings.azure_openai_api_version or "2024-08-01-preview"
        self._init_client()
        if settings.app_env != "prod":
            from src.cost_control import get_token_budget

            get_token_budget().reset()

    def _init_client(self) -> None:
        """Initialize LLM client (Azure or Standard OpenAI)."""
        if not AZURE_AVAILABLE:
            logger.warning("LLM libraries not available.")
            return

        # 1. Try Azure OpenAI
        endpoint = settings.azure_openai_endpoint
        azure_key = settings.azure_openai_api_key

        # Skip if key is placeholder
        if azure_key and "your-api-key" in azure_key.lower():
            logger.info("Azure OpenAI key is placeholder, skipping to Standard OpenAI.")
            azure_key = None

        if endpoint and azure_key:
            try:
                self.client = AzureOpenAI(
                    azure_endpoint=endpoint,
                    api_key=azure_key,
                    api_version=self.api_version,
                )
                self.async_client = AsyncAzureOpenAI(
                    azure_endpoint=endpoint,
                    api_key=azure_key,
                    api_version=self.api_version,
                )
                logger.info(f"✓ Azure OpenAI clients initialized (deployment: {self.deployment_name})")
                return
            except Exception as e:
                logger.warning(f"Failed to initialize Azure OpenAI client: {e}")

        # 2. Fallback to Standard OpenAI
        openai_key = settings.openai_api_key
        if openai_key:
            try:
                self.client = OpenAI(api_key=openai_key)
                self.async_client = AsyncOpenAI(api_key=openai_key)
                self.deployment_name = "gpt-4o-mini"  # Default for standard OpenAI
                logger.info(f"✓ Standard OpenAI clients initialized (model: {self.deployment_name})")
                return
            except Exception as e:
                logger.warning(f"Failed to initialize Standard OpenAI client: {e}")

        logger.warning(
            "No valid LLM configuration found (Azure or Standard OpenAI). LLM capabilities will be disabled."
        )

    def is_available(self) -> bool:
        """Check if LLM is ready to use."""
        return self.client is not None or self.async_client is not None

    async def generate_async(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3,
        max_tokens: int = 500,
        retries: int = 3,
        base_delay: float = 1.0,
        json_mode: bool = False,
    ) -> dict[str, Any]:
        """
        Generate completion asynchronously with retry logic.

        Returns:
            Dict containing:
            - content: str
            - usage: dict (prompt_tokens, completion_tokens, total_tokens)
            - model: str
        """
        if not self.async_client:
            if settings.app_env != "prod":
                logger.info(
                    f"Using Mock LLM Response (Async LLM Client not configured). Prompt starts with: {user_prompt[:50]}..."
                )

                # Dynamic Mock Response based on prompt content
                mock_data = {
                    "status": "success",
                    "outcome": "Simulated success in mock mode.",
                    "is_safe": True,
                    "analysis": "Mock analysis performed.",
                    "plan": {"steps": [{"id": "mock_step_1", "agent": "GeneralistAgent", "action": "mock"}]},
                    "evolution_score": 0.8,
                    "structural_changes": ["None (Mock)"],
                }

                # Handle decomposition to domains
                if (
                    "Break this goal into 2-3 high-level Swarm Domains" in user_prompt
                    or "decompose" in user_prompt.lower()
                ):
                    mock_data = [
                        {"domain": "Strategic", "task": "Mock strategic planning"},
                        {"domain": "Technical", "task": "Mock technical implementation"},
                        {"domain": "Operational", "task": "Mock operational execution"},
                    ]
                # Handle budget allocation
                elif "Phase 49: Autonomous Economic Governance - Budget Allocation" in user_prompt:
                    mock_data = {
                        "total_token_limit": 50000,
                        "cost_threshold_usd": 2.50,
                        "resource_priorities": {"Strategic": 0.4, "Technical": 0.4, "Operational": 0.2},
                        "economic_rationale": "Mock economic rationale for budget allocation.",
                    }
                # Handle governance audit
                elif "Evaluate if this team composition" in user_prompt:
                    mock_data = {
                        "is_approved": True,
                        "risk_level": "low",
                        "findings": ["No significant risks detected in mock mode."],
                        "mitigations": ["Continue with standard safety protocols."],
                    }
                # Handle trust verification
                elif "Zero-Trust Security Verification" in user_prompt:
                    mock_data = {"is_authorized": True, "reason": "Authorized in mock mode.", "trust_impact": 0.1}
                # Handle ecosystem impact
                elif "evaluate_ecosystem_impact" in user_prompt.lower() or "Ecosystem Governance" in user_prompt:
                    mock_data = {"is_compliant": True, "impact_score": 0.9, "required_adjustments": []}

                return {
                    "content": json.dumps(mock_data)
                    if json_mode
                    else "This is a mock LLM response because no API keys are configured.",
                    "usage": {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20},
                    "model": "mock-model",
                }
            raise RuntimeError("Async LLM Client is not configured.")

        from src.cost_control import get_token_budget

        budget = get_token_budget()
        if not budget.check_and_reserve():
            raise RuntimeError("Token budget exceeded. Operation blocked by Cost Control.")

        # Self-healing: Dynamic Throttling if budget is low
        status = budget.get_status()
        original_max_tokens = max_tokens
        if status.used > (status.limit * 0.8):
            max_tokens = max(50, int(max_tokens * 0.5))
            logger.warning(
                f"Self-healing active: High budget usage ({status.used}/{status.limit}). "
                f"Throttling max_tokens: {original_max_tokens} -> {max_tokens}"
            )

        last_exception = None
        with trace_operation("llm_generate_async", {"model": self.deployment_name}) as span:
            if original_max_tokens != max_tokens:
                span.set_attribute("llm.throttled", True)
                span.set_attribute("llm.original_max_tokens", original_max_tokens)
            for attempt in range(retries + 1):
                try:
                    kwargs = {
                        "model": self.deployment_name,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        "temperature": temperature,
                        "max_tokens": max_tokens,
                    }
                    if json_mode:
                        kwargs["response_format"] = {"type": "json_object"}

                    response = await self.async_client.chat.completions.create(**kwargs)
                    content = response.choices[0].message.content
                    usage = {
                        "prompt_tokens": response.usage.prompt_tokens,
                        "completion_tokens": response.usage.completion_tokens,
                        "total_tokens": response.usage.total_tokens,
                    }
                    get_token_budget().consume(usage["total_tokens"])

                    # Update context variable for token usage tracking (in-place for task propagation)
                    current_usage = token_usage_var.get()
                    current_usage["prompt_tokens"] += usage["prompt_tokens"]
                    current_usage["completion_tokens"] += usage["completion_tokens"]
                    current_usage["total_tokens"] += usage["total_tokens"]

                    if hasattr(span, "set_attribute"):
                        span.set_attribute("llm.prompt_tokens", usage["prompt_tokens"])
                        span.set_attribute("llm.completion_tokens", usage["completion_tokens"])
                        span.set_attribute("llm.total_tokens", usage["total_tokens"])

                    return {"content": content, "usage": usage, "model": response.model}

                except Exception as e:
                    last_exception = e
                    if attempt < retries:
                        delay = (base_delay * (2**attempt)) + random.uniform(0, 0.5)
                        logger.warning(
                            f"Async LLM call failed (attempt {attempt + 1}/{retries + 1}): {e}. Retrying in {delay:.2f}s..."
                        )
                        await asyncio.sleep(delay)
                    else:
                        logger.error(f"Async LLM call failed after {retries + 1} attempts: {e}")
                        if hasattr(span, "record_exception"):
                            span.record_exception(e)
                            span.set_status(trace.Status(trace.StatusCode.ERROR))
                        raise

            raise last_exception or RuntimeError("Unknown error in async LLM generation")

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3,
        max_tokens: int = 500,
        retries: int = 3,
        base_delay: float = 1.0,
        json_mode: bool = False,
    ) -> dict[str, Any]:
        """
        Generate completion with retry logic.

        Args:
            ...
            json_mode: If True, enforces JSON output format

        Returns:
            Dict containing:
            - content: str
            - usage: dict (prompt_tokens, completion_tokens, total_tokens)
            - model: str

        Raises:
            RuntimeError: If LLM is not configured or budget exceeded
            Exception: If call fails after retries
        """
        if not self.client:
            raise RuntimeError("LLM Client is not configured or failed to initialize.")

        # Check budget before proceeding
        from src.cost_control import get_token_budget

        budget = get_token_budget()
        if not budget.check_and_reserve():
            raise RuntimeError("Token budget exceeded. Operation blocked by Cost Control.")

        # Self-healing: Dynamic Throttling if budget is low
        status = budget.get_status()
        original_max_tokens = max_tokens
        if status.used > (status.limit * 0.8):
            max_tokens = max(50, int(max_tokens * 0.5))
            logger.warning(
                f"Self-healing active: High budget usage ({status.used}/{status.limit}). "
                f"Throttling max_tokens: {original_max_tokens} -> {max_tokens}"
            )

        last_exception = None

        # Trace the LLM operation
        with trace_operation("llm_generate", {"model": self.deployment_name}) as span:
            if original_max_tokens != max_tokens:
                span.set_attribute("llm.throttled", True)
                span.set_attribute("llm.original_max_tokens", original_max_tokens)
            for attempt in range(retries + 1):
                try:
                    kwargs = {
                        "model": self.deployment_name,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        "temperature": temperature,
                        "max_tokens": max_tokens,
                    }

                    if json_mode:
                        kwargs["response_format"] = {"type": "json_object"}

                    response = self.client.chat.completions.create(**kwargs)

                    content = response.choices[0].message.content
                    usage = {
                        "prompt_tokens": response.usage.prompt_tokens,
                        "completion_tokens": response.usage.completion_tokens,
                        "total_tokens": response.usage.total_tokens,
                    }

                    # Record consumption
                    get_token_budget().consume(usage["total_tokens"])

                    # Update context variable for token usage tracking (in-place for task propagation)
                    current_usage = token_usage_var.get()
                    current_usage["prompt_tokens"] += usage["prompt_tokens"]
                    current_usage["completion_tokens"] += usage["completion_tokens"]
                    current_usage["total_tokens"] += usage["total_tokens"]

                    # Add token usage to span
                    if hasattr(span, "set_attribute"):
                        span.set_attribute("llm.prompt_tokens", usage["prompt_tokens"])
                        span.set_attribute("llm.completion_tokens", usage["completion_tokens"])
                        span.set_attribute("llm.total_tokens", usage["total_tokens"])

                    return {"content": content, "usage": usage, "model": response.model}

                except Exception as e:
                    last_exception = e
                    if attempt < retries:
                        delay = (base_delay * (2**attempt)) + random.uniform(0, 0.5)
                        logger.warning(
                            f"LLM call failed (attempt {attempt + 1}/{retries + 1}): {e}. Retrying in {delay:.2f}s..."
                        )
                        time.sleep(delay)
                    else:
                        logger.error(f"LLM call failed after {retries + 1} attempts: {e}")
                        if hasattr(span, "record_exception"):
                            span.record_exception(e)
                            span.set_status(trace.Status(trace.StatusCode.ERROR))
                        raise

            # Should not reach here
            raise last_exception or RuntimeError("Unknown error in LLM generation")
