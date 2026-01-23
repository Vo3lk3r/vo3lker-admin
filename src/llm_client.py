"""
Shared LLM Client for Vo3lk3r.

Provides a unified interface for Azure OpenAI (Claude Sonnet 4)
with built-in error handling, retry logic, and cost governance integration.
"""

from __future__ import annotations

import logging
import random
import time
from typing import Any

from opentelemetry import trace

from src.config import settings
from src.tracing import trace_operation

logger = logging.getLogger(__name__)

# Try to import Azure OpenAI from openai package
try:
    from openai import AzureOpenAI

    AZURE_AVAILABLE = True
except ImportError:
    AZURE_AVAILABLE = False


class LLMClient:
    """
    Unified LLM Client wrapper.

    Usage:
        client = LLMClient()
        response = client.generate(
            system_prompt="You are...",
            user_prompt="Hello",
            max_tokens=200
        )
    """

    def __init__(self):
        self.client = None
        self.deployment_name = settings.azure_openai_deployment or "claude-sonnet-4"
        self.api_version = settings.azure_openai_api_version or "2024-08-01-preview"
        self._init_client()

    def _init_client(self) -> None:
        """Initialize Azure OpenAI client if credentials are available."""
        if not AZURE_AVAILABLE:
            logger.warning("openai package not installed. Install with: pip install openai")
            return

        try:
            endpoint = settings.azure_openai_endpoint
            api_key = settings.azure_openai_api_key

            if not endpoint or not api_key:
                logger.warning(
                    "AZURE_OPENAI_ENDPOINT or AZURE_OPENAI_API_KEY not set. LLM capabilities will be disabled."
                )
                return

            self.client = AzureOpenAI(
                endpoint=endpoint,
                api_key=api_key,
                api_version=self.api_version,
            )
            logger.info(f"✓ Azure OpenAI client initialized (deployment: {self.deployment_name})")
        except Exception as e:
            logger.warning(f"Failed to initialize Azure OpenAI client: {e}")
            self.client = None

    def is_available(self) -> bool:
        """Check if LLM is ready to use."""
        return self.client is not None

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

        last_exception = None

        # Trace the LLM operation
        with trace_operation("llm_generate", {"model": self.deployment_name}) as span:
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
                    budget.consume(usage["total_tokens"])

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
