"""
SmartRetryAgent - Self-correcting agent wrapper.

Uses LLM to analyze agent failures and generate improved inputs for retries.
"""

from __future__ import annotations

import asyncio
from typing import Any

from src.agents.base import Agent, AgentResult
from src.llm_client import LLMClient
from src.prompts import render


class SmartRetryAgent(Agent):
    """
    Wrapper around an existing agent that adds intelligent retry capabilities.

    If the inner agent fails, this wrapper uses an LLM to analyze the error
    and generate a modified input payload for the next attempt.
    """

    def __init__(self, inner_agent: Agent, llm_client: LLMClient | None = None) -> None:
        """
        Initialize the wrapper.

        Args:
            inner_agent: The agent to wrap
            llm_client: Optional LLM client (defaults to new instance)
        """
        super().__init__(inner_agent.config, inner_agent.memory)
        self.inner_agent = inner_agent
        self.llm = llm_client or LLMClient()

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """
        Delegate execution to inner agent, but intercept failures.
        Note: The base Agent.run() handles standard retries (count-based).
        To implement *smart* retry with modified input, we need to override run()
        or handle the loop ourselves.

        Since Agent.run() is final-ish, we should probably override run() completely
        to control the retry loop logic, OR we rely on _execute being called once
        and we handle the retries internally within _execute.

        Let's handle retries internally within _execute to avoid fighting BaseAgent logic.
        But BaseAgent already has a retry loop.

        Better approach: Override run() to replace the standard retry loop with our smart one.
        """
        # This method won't be called if we override run(), but let's keep it safe.
        return await self.inner_agent._execute(input_data)

    async def run(self, input_data: dict[str, Any]) -> AgentResult:
        """
        Execute agent with SMART retry logic.
        Overrides BaseAgent.run() to inject LLM-based correction between attempts.
        """
        import time

        start_time = time.time()
        retries_used = 0

        # Reset token usage for this run
        from src.llm_client import token_usage_var

        self.logger.info(f"DEBUG: SmartRetryAgent token_usage_var type: {type(token_usage_var)}")
        if hasattr(token_usage_var, "set"):
            token_usage_var.set({"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0})
        else:
            self.logger.error(
                f"CRITICAL: SmartRetryAgent token_usage_var is NOT a ContextVar! Type: {type(token_usage_var)}, Value: {token_usage_var}"
            )

        current_input = input_data.copy()

        # We use the config's retry count
        max_attempts = self.config.retries + 1

        for attempt in range(max_attempts):
            try:
                # Delegate to inner agent's _execute directly to bypass its own retry loop
                # We want to manage the retries here.
                if self.tracer:
                    with self.tracer.start_as_current_span(f"smart_agent.{self.config.name}") as span:
                        span.set_attribute("attempt", attempt + 1)
                        span.set_attribute("is_retry", attempt > 0)

                        output = await self.inner_agent._execute(current_input)
                else:
                    output = await self.inner_agent._execute(current_input)

                # Validation (from base class logic)
                self.inner_agent._validate_output(output)

                # Collect token usage from LLMClient context
                from src.llm_client import token_usage_var

                token_usage = token_usage_var.get()
                self.logger.info(f"DEBUG: SmartRetryAgent collected token_usage: {token_usage}")

                return AgentResult(
                    agent_name=self.config.name,
                    status="success",
                    output=output,
                    duration_seconds=time.time() - start_time,
                    retries_used=retries_used,
                    token_usage=token_usage if token_usage and token_usage.get("total_tokens", 0) > 0 else None,
                )

            except Exception as e:
                will_retry = attempt < self.config.retries
                if will_retry:
                    retries_used += 1
                error_msg = str(e)
                self.logger.warning(f"Attempt {attempt + 1} failed: {error_msg}")

                if will_retry:
                    # Smart Correction Step
                    if self.llm.is_available():
                        self.logger.info("Analyzing failure with LLM...")
                        try:
                            correction = await self._analyze_error(current_input, error_msg)
                            if correction:
                                self.logger.info(f"Applying correction: {correction.get('reason')}")
                                # Merge correction into input
                                current_input.update(correction.get("new_input", {}))
                        except Exception as llm_err:
                            self.logger.error(f"Smart correction failed: {llm_err}")

                    delay = self.config.retry_delay * (2**attempt)
                    await asyncio.sleep(delay)
                    continue

                return AgentResult(
                    agent_name=self.config.name,
                    status="failure",
                    output={},
                    error=error_msg,
                    duration_seconds=time.time() - start_time,
                    retries_used=retries_used,
                )

        return AgentResult(
            agent_name=self.config.name,
            status="failure",
            output={},
            error="Max retries exceeded",
            duration_seconds=time.time() - start_time,
            retries_used=retries_used,
        )

    async def _analyze_error(self, original_input: dict, error_msg: str) -> dict | None:
        """
        Ask LLM and SelfCorrectionEngine to analyze the error and suggest input modifications.
        """
        # 1. Deterministic correction from SelfCorrectionEngine
        try:
            from src.optimization.self_correction import SelfCorrectionEngine

            engine = SelfCorrectionEngine()
            diagnosis = {
                "failed_agent": self.config.name,
                "error": error_msg,
                "last_input": original_input,
                "primary_reason": "execution_failure",
            }
            corrections = await engine.suggest_corrections(diagnosis)
            if corrections:
                # Find parameter adjustments or input modifications
                for corr in corrections:
                    corr_type = corr.get("type")
                    param = corr.get("parameter")

                    if corr_type == "parameter_adjustment" and param in original_input:
                        self.logger.info(f"PHASE 86: Applying deterministic parameter adjustment for {param}")
                        return {"reason": corr.get("reason"), "new_input": {param: corr.get("suggested_value")}}

                    if corr_type == "input_modification":
                        self.logger.info(f"PHASE 86: Applying deterministic input modification for {param}")
                        return {"reason": corr.get("reason"), "new_input": {param: corr.get("suggested_value")}}
        except Exception as e:
            self.logger.warning(f"SelfCorrectionEngine failed: {e}")

        # 2. Fallback to LLM analysis
        system_msg = render("error_correction_system")
        user_msg = render(
            "error_correction_analysis",
            agent_name=self.config.name,
            input_snippet=str(original_input)[:500],
            error_msg=error_msg,
        )

        response = await self.llm.generate_async(
            system_prompt=system_msg,
            user_prompt=user_msg,
            max_tokens=300,
            json_mode=True,
        )

        import json

        try:
            content = response["content"]
            # Extract JSON if wrapped in markdown
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]

            return json.loads(content)
        except Exception:
            return None
