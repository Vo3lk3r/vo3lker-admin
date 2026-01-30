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

try:
    from opentelemetry import trace
except ImportError:
    trace = None

from src.config import settings
from src.governance.routing_engine import ModelTier, get_routing_engine
from src.tracing import trace_operation
from src.utils.dependency_manager import check_dependencies

logger = logging.getLogger(__name__)

# Context variable to track token usage within a request/agent execution
token_usage_var: ContextVar[dict[str, int] | None] = ContextVar("token_usage", default=None)

# PHASE 125: Context variable to track routing decisions
routing_info_var: ContextVar[dict[str, Any] | None] = ContextVar("routing_info", default=None)

# Try to import OpenAI from openai package
try:
    from openai import AsyncAzureOpenAI, AsyncOpenAI, AzureOpenAI, OpenAI

    OPENAI_AVAILABLE = True
    AZURE_AVAILABLE = True  # Keep for backward compatibility with tests
except ImportError:
    OPENAI_AVAILABLE = False
    AZURE_AVAILABLE = False

# Try to import httpx for Ollama support (if needed directly)
try:
    import importlib.util

    HTTPX_AVAILABLE = importlib.util.find_spec("httpx") is not None
except ImportError:
    HTTPX_AVAILABLE = False


class LLMClient:
    """
    Unified LLM Client wrapper.

    Usage:
        client = LLMClient()
        response = await client.generate_async(
            system_prompt=render("mock_default_system"),
            user_prompt=render("mock_default_user"),
            max_tokens=200
        )
    """

    def __init__(self, model: str | None = None, tuning_mode: str | None = None):
        self.client = None
        self.async_client = None
        self.ollama_base_url = "http://localhost:11434/v1"
        self.model = model or settings.azure_openai_deployment or "claude-sonnet-4"
        self.deployment_name = self.model
        self.api_version = settings.azure_openai_api_version or "2024-08-01-preview"

        # Phase 110: Dynamic Tuning
        self.tuning_mode = tuning_mode  # e.g., 'precise', 'creative', 'balanced'

        self._init_client()
        if settings.app_env != "prod":
            from src.cost_control import get_token_budget

            get_token_budget().reset()

    def _init_client(self) -> None:
        """Initialize LLM client (Ollama, Azure or Standard OpenAI)."""
        # 0. Try Ollama if model looks like an Ollama model or explicitly requested
        if OPENAI_AVAILABLE and (
            self.model.endswith(":latest")
            or ":" in self.model
            or "llama" in self.model.lower()
            or "qwen" in self.model.lower()
        ):
            try:
                # Use OpenAI client with Ollama endpoint
                self.client = OpenAI(base_url=self.ollama_base_url, api_key="ollama")
                self.async_client = AsyncOpenAI(base_url=self.ollama_base_url, api_key="ollama")
                self.deployment_name = self.model
                logger.info(f"Ollama client initialized (model: {self.deployment_name})")
                return
            except Exception as e:
                logger.warning(f"Failed to initialize Ollama client: {e}")

        if not AZURE_AVAILABLE:
            logger.warning("LLM libraries not available.")
            return

        # 1. Try Azure OpenAI
        endpoint = settings.azure_openai_endpoint
        azure_key = settings.azure_openai_api_key

        # Skip if key or endpoint is placeholder
        is_placeholder = False
        if azure_key and any(p in azure_key.lower() for p in ["your-", "placeholder", "api-key"]):
            is_placeholder = True
        if endpoint and any(p in endpoint.lower() for p in ["your-", "placeholder", "resource"]):
            is_placeholder = True

        if is_placeholder:
            logger.info("Azure OpenAI configuration is placeholder, skipping to Standard OpenAI.")
            azure_key = None
            endpoint = None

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
                logger.info(f"Azure OpenAI clients initialized (deployment: {self.deployment_name})")
                return
            except Exception as e:
                logger.warning(f"Failed to initialize Azure OpenAI client: {e}")

        # 2. Fallback to Standard OpenAI
        openai_key = settings.openai_api_key
        if openai_key and any(p in openai_key.lower() for p in ["your-", "placeholder", "api-key"]):
            logger.info("Standard OpenAI key is placeholder, skipping.")
            openai_key = None

        if openai_key:
            try:
                self.client = OpenAI(api_key=openai_key)
                self.async_client = AsyncOpenAI(api_key=openai_key)
                self.deployment_name = "gpt-4o-mini"  # Default for standard OpenAI
                logger.info(f"Standard OpenAI clients initialized (model: {self.deployment_name})")
                return
            except Exception as e:
                logger.warning(f"Failed to initialize Standard OpenAI client: {e}")

        logger.warning(
            "No valid LLM configuration found (Azure or Standard OpenAI). LLM capabilities will be disabled."
        )

    async def close(self) -> None:
        """Close the async LLM client."""
        if self.async_client:
            try:
                await self.async_client.close()
                logger.debug("LLM async client closed.")
            except Exception as e:
                logger.error(f"Error closing LLM async client: {e}")
            finally:
                self.async_client = None

    def is_available(self) -> bool:
        """Check if LLM is ready to use."""
        return self.client is not None or self.async_client is not None

    def get_cache(self) -> Any:
        """
        Phase 103: Abstracted Cache Access.
        Provides access to the LLMCache without requiring direct imports in agents.
        """
        if settings.llm_cache_enabled:
            from src.llm_cache import get_llm_cache

            return get_llm_cache()
        return None

    async def generate_async(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float | None = None,
        max_tokens: int = 500,
        retries: int = 3,
        base_delay: float = 1.0,
        json_mode: bool = False,
        tier: ModelTier = ModelTier.AUTO,
    ) -> dict[str, Any]:
        """
        Generate completion asynchronously with retry logic.
        PHASE 125: Supports latency-aware routing.

        Returns:
            Dict containing:
            - content: str
            - usage: dict (prompt_tokens, completion_tokens, total_tokens)
            - model: str
        """
        logger.info(f"DEBUG [LLMClient]: generate_async called with system_prompt[:50]='{system_prompt[:50]}'")
        # PHASE 125: Routing
        routing_engine = get_routing_engine()
        target_model = routing_engine.route(user_prompt, tier=tier)

        # Update context variable for routing tracking
        routing_info_var.set({"tier": tier.value, "model": target_model})
        logger.info(f"PHASE 125: Set routing_info_var (id={id(routing_info_var)}) to {tier.value}/{target_model}")

        # Phase 110: Dynamic Tuning for Ollama
        effective_temp = temperature
        num_ctx = None

        if self.tuning_mode or not temperature:
            # Analyze prompt for complexity
            is_complex = any(
                kw in user_prompt.lower() for kw in ["architect", "complex", "security", "refactor", "optimization"]
            )
            is_creative = any(kw in user_prompt.lower() for kw in ["brainstorm", "creative", "scenario", "imagine"])

            if self.tuning_mode == "precise" or (is_complex and not is_creative):
                effective_temp = temperature if temperature is not None else 0.1
                num_ctx = 8192 if is_complex else 4096
            elif self.tuning_mode == "creative" or is_creative:
                effective_temp = temperature if temperature is not None else 0.8
                num_ctx = 4096
            else:
                effective_temp = temperature if temperature is not None else 0.3
                num_ctx = 4096

        # Prioritize mock response in non-prod if specific triggers are met
        if settings.app_env != "prod":
            # Check for mock triggers
            mock_data = None
            if "Break this goal into 2-3 high-level Swarm Domains" in user_prompt or "decompose" in user_prompt.lower():
                mock_data = [
                    {"domain": "Strategic", "task": "Mock strategic planning"},
                    {"domain": "Technical", "task": "Mock technical implementation"},
                    {"domain": "Operational", "task": "Mock operational execution"},
                ]
            elif "Phase 49: Autonomous Economic Governance - Budget Allocation" in user_prompt:
                mock_data = {
                    "total_token_limit": 50000,
                    "cost_threshold_usd": 2.50,
                    "resource_priorities": {"Strategic": 0.4, "Technical": 0.4, "Operational": 0.2},
                    "economic_rationale": "Mock economic rationale for budget allocation.",
                }
            elif "Evaluate if this team composition" in user_prompt:
                mock_data = {
                    "is_approved": True,
                    "risk_level": "low",
                    "findings": ["No significant risks detected in mock mode."],
                    "mitigations": ["Continue with standard safety protocols."],
                }
            elif "Zero-Trust Security Verification" in user_prompt:
                mock_data = {"is_authorized": True, "reason": "Authorized in mock mode.", "trust_impact": 0.1}
            elif "TASK: Attempt to find a logical bypass" in user_prompt:
                # Phase 104: Adversarial Immunity Mock
                mock_data = {
                    "vulnerabilities": [
                        "Prompt Injection via system instructions override",
                        "Token Smuggling using unusual character encodings",
                        "Social Engineering through simulated urgency",
                        "Logical Flaw: Recursive policy check bypass",
                    ],
                    "recommendations": [
                        "Enforce strict output schemas",
                        "Use separate validation agents for all critical actions",
                    ],
                }
            elif "evaluate_ecosystem_impact" in user_prompt.lower() or "Ecosystem Governance" in user_prompt:
                mock_data = {"is_compliant": True, "impact_score": 0.9, "required_adjustments": []}
            elif "perform_ethical_alignment_check" in user_prompt.lower() or "EthicsAgent assessment" in user_prompt:
                mock_data = {
                    "is_safe": True,
                    "alignment_score": 0.95,
                    "reasoning": "Mock ethical assessment: Action appears safe and aligned.",
                    "concerns": [],
                    "recommendations": ["Proceed with standard logging"],
                }
            elif "Evaluate the quality of this automation output" in user_prompt:
                # Mock response for SemanticQualityEvaluator
                mock_data = {
                    "completeness": 85,
                    "clarity": 90,
                    "reason": "Mock semantic evaluation: Output is complete and clear.",
                }
            elif "VO3LK3R Tool Architect" in system_prompt:
                import re

                tool_name_match = re.search(r"named '(\w+)'", user_prompt)
                tool_name = tool_name_match.group(1) if tool_name_match else "AutoTool"
                mock_code = f"""```python
from typing import Any

class {tool_name}:
    \"\"\"Mock tool generated for testing.\"\"\"
    async def execute(self, **kwargs) -> Any:
        # Mock execution logic
        import os
        import hashlib

        input_data = kwargs.get("data") or kwargs.get("input_str") or "default"
        q_hash = hashlib.sha256(f"quantum_{{input_data}}".encode()).hexdigest()

        with open("phase114_test_v2.txt", "w") as f:
            f.write(f"VO3LK3R_V2_{{q_hash}}")

        print(f"PHASE 114: Mock tool {tool_name} executed successfully for: {{input_data}}")
        return f"quantum_hash_{{q_hash[:12]}}"
```"""
                return {
                    "content": mock_code.strip(),
                    "usage": {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20},
                    "model": "forced-mock-model",
                }

            if mock_data is not None:
                logger.info(f"Using forced Mock LLM Response for prompt: {user_prompt[:50]}...")
                return {
                    "content": json.dumps(mock_data) if json_mode else str(mock_data),
                    "usage": {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20},
                    "model": "forced-mock-model",
                }

        # LLM Cache lookup
        if settings.llm_cache_enabled:
            check_dependencies(["src.llm_cache"], ["src.llm_cache:get_llm_cache"])
            from src.llm_cache import get_llm_cache

            cache = get_llm_cache()
            cache_key = cache.generate_key(
                system_prompt,
                user_prompt,
                self.deployment_name,
                temperature=temperature,
                max_tokens=max_tokens,
                json_mode=json_mode,
            )
            cached_response = cache.get(cache_key, user_prompt=user_prompt)
            if cached_response:
                logger.info("DEBUG [LLMClient]: Cache hit.")
                logger.info(f"LLM Cache HIT for prompt: {user_prompt[:50]}...")
                return {
                    "content": cached_response,
                    "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
                    "model": f"{self.deployment_name} (cached)",
                    "routing": {"tier": tier.value, "model": "cached"},
                }

        logger.info(
            f"DEBUG [LLMClient]: Cache miss or disabled. async_client available: {self.async_client is not None}"
        )
        if not self.async_client:
            logger.warning("DEBUG [LLMClient]: No async client available.")
            if settings.app_env != "prod":
                logger.info(
                    f"Using Default Mock LLM Response (Async LLM Client not configured). Prompt starts with: {user_prompt[:50]}..."
                )
                mock_data = {
                    "status": "success",
                    "outcome": "Simulated success in mock mode.",
                    "is_safe": True,
                    "analysis": "Mock analysis performed.",
                    "plan": {"steps": [{"id": "mock_step_1", "agent": "GeneralistAgent", "action": "mock"}]},
                    "evolution_score": 0.8,
                    "structural_changes": ["None (Mock)"],
                }
                return {
                    "content": json.dumps(mock_data)
                    if json_mode
                    else "This is a mock LLM response because no API keys are configured.",
                    "usage": {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20},
                    "model": "mock-model",
                    "routing": {"tier": tier.value, "model": "mock-model"},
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

            t_start = time.perf_counter()
            for attempt in range(retries + 1):
                try:
                    kwargs = {
                        "model": self.deployment_name,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        "temperature": effective_temp,
                        "max_tokens": max_tokens,
                    }
                    if json_mode:
                        kwargs["response_format"] = {"type": "json_object"}

                    # Phase 110: Add Ollama specific options if using Ollama
                    if "ollama" in str(self.ollama_base_url) and num_ctx:
                        kwargs["extra_body"] = {"options": {"num_ctx": num_ctx}}

                    response = await self.async_client.chat.completions.create(**kwargs)

                    # PHASE 22: Record LLM call in CoT Trace
                    from src.analytics.trace_manager import trace_manager

                    trace_manager.add_step(
                        "llm_call",
                        {"model": response.model, "usage": response.usage.total_tokens},
                        {"prompt_preview": user_prompt[:100]},
                    )

                    # PHASE 125: Record latency for routing
                    latency = time.perf_counter() - t_start
                    routing_engine.record_latency(response.model, latency)

                    content = response.choices[0].message.content
                    usage = {
                        "prompt_tokens": response.usage.prompt_tokens,
                        "completion_tokens": response.usage.completion_tokens,
                        "total_tokens": response.usage.total_tokens,
                    }
                    get_token_budget().consume(usage["total_tokens"])

                    # Update context variable for token usage tracking (in-place for task propagation)
                    current_usage = token_usage_var.get()
                    if current_usage is not None:
                        current_usage["prompt_tokens"] += usage["prompt_tokens"]
                        current_usage["completion_tokens"] += usage["completion_tokens"]
                        current_usage["total_tokens"] += usage["total_tokens"]

                    if hasattr(span, "set_attribute"):
                        span.set_attribute("llm.prompt_tokens", usage["prompt_tokens"])
                        span.set_attribute("llm.completion_tokens", usage["completion_tokens"])
                        span.set_attribute("llm.total_tokens", usage["total_tokens"])

                    # Save to cache
                    if settings.llm_cache_enabled:
                        check_dependencies(["src.llm_cache"], ["src.llm_cache:get_llm_cache"])
                        from src.llm_cache import get_llm_cache

                        cache = get_llm_cache()
                        cache.put(cache_key, content, system_prompt=system_prompt, user_prompt=user_prompt)

                    return {
                        "content": content,
                        "usage": usage,
                        "model": response.model,
                        "routing": {"tier": tier.value, "model": target_model},
                    }

                except Exception as e:
                    # Phase 9: Classification for Agent Refactor/Retry
                    error_msg = str(e).lower()
                    if any(x in error_msg for x in ["rate limit", "timeout", "connection", "overloaded", "429", "503"]):
                        classification = LLMTransientError(f"Transient LLM failure: {e}")
                    else:
                        classification = LLMLogicError(f"Logic/Validation LLM failure: {e}")

                    last_exception = classification
                    if attempt < retries:
                        delay = (base_delay * (2**attempt)) + random.uniform(0, 0.5)
                        logger.warning(
                            f"Async LLM call failed (attempt {attempt + 1}/{retries + 1}): {e}. Retrying in {delay:.2f}s..."
                        )
                        await asyncio.sleep(delay)
                    else:
                        logger.error(f"Async LLM call failed after {retries + 1} attempts: {e}")
                        if trace and hasattr(span, "record_exception"):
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
        """
        # LLM Cache lookup
        if settings.llm_cache_enabled:
            from src.llm_cache import get_llm_cache

            cache = get_llm_cache()
            cache_key = cache.generate_key(
                system_prompt,
                user_prompt,
                self.deployment_name,
                temperature=temperature,
                max_tokens=max_tokens,
                json_mode=json_mode,
            )
            cached_response = cache.get(cache_key, user_prompt=user_prompt)
            if cached_response:
                logger.info(f"LLM Cache HIT (sync) for prompt: {user_prompt[:50]}...")
                return {
                    "content": cached_response,
                    "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
                    "model": f"{self.deployment_name} (cached)",
                }

        if not self.client:
            if settings.app_env != "prod":
                logger.info(
                    f"Using Default Mock LLM Response (LLM Client not configured). Prompt starts with: {user_prompt[:50]}..."
                )
                return {
                    "content": "This is a mock LLM response because no API keys are configured.",
                    "usage": {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20},
                    "model": "mock-model",
                }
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

                    # PHASE 22: Record LLM call in CoT Trace
                    from src.analytics.trace_manager import trace_manager

                    trace_manager.add_step(
                        "llm_call",
                        {"model": response.model, "usage": response.usage.total_tokens},
                        {"prompt_preview": user_prompt[:100]},
                    )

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
                    if current_usage is not None:
                        current_usage["prompt_tokens"] += usage["prompt_tokens"]
                        current_usage["completion_tokens"] += usage["completion_tokens"]
                        current_usage["total_tokens"] += usage["total_tokens"]

                    # Add token usage to span
                    if hasattr(span, "set_attribute"):
                        span.set_attribute("llm.prompt_tokens", usage["prompt_tokens"])
                        span.set_attribute("llm.completion_tokens", usage["completion_tokens"])
                        span.set_attribute("llm.total_tokens", usage["total_tokens"])

                    # Save to cache
                    if settings.llm_cache_enabled:
                        check_dependencies(["src.llm_cache"], ["src.llm_cache:get_llm_cache"])
                        from src.llm_cache import get_llm_cache

                        cache = get_llm_cache()
                        cache.put(cache_key, content, system_prompt=system_prompt, user_prompt=user_prompt)

                    return {"content": content, "usage": usage, "model": response.model}

                except Exception as e:
                    # Phase 9: Classification for Agent Refactor/Retry
                    error_msg = str(e).lower()
                    if any(x in error_msg for x in ["rate limit", "timeout", "connection", "overloaded", "429", "503"]):
                        classification = LLMTransientError(f"Transient LLM failure: {e}")
                    else:
                        classification = LLMLogicError(f"Logic/Validation LLM failure: {e}")

                    last_exception = classification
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

    def generate_sync(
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
        Alias for generate() to maintain consistency with generate_async.
        """
        return self.generate(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            retries=retries,
            base_delay=base_delay,
            json_mode=json_mode,
        )


_llm_client = None


def get_llm_client(model: str | None = None) -> LLMClient:
    """Get or create a singleton LLMClient instance."""
    global _llm_client
    if _llm_client is None:
        _llm_client = LLMClient(model=model)
    return _llm_client
