"""
Agent base class - Unified interface for all vo3lkr agents.

Provides common functionality:
- Input/output schema validation
- Async execution with lifecycle hooks
- Built-in logging + OpenTelemetry tracing
- Automatic retry logic with exponential backoff
- State management integration
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Any

import structlog

from src.logging_config import get_logger

try:
    from src.tracing import get_tracer

    _tracer = get_tracer(__name__)
    _tracing_available = True
except Exception:
    _tracer = None
    _tracing_available = False


logger = get_logger(__name__)


@dataclass(frozen=True)
class AgentConfig:
    """Configuration for an agent."""

    name: str
    """Agent identifier"""

    agent_type: str
    """Agent type (e.g., 'autopilot', 'compliance', 'content_build')"""

    goal: str = ""
    """The high-level objective of this agent (Phase 68)"""

    timeout: int = 600
    """Execution timeout in seconds"""

    retries: int = 2
    """Number of retries on failure"""

    retry_delay: float = 1.0
    """Initial retry delay in seconds (exponential backoff)"""

    tags: dict[str, str] = field(default_factory=dict)
    """Optional tags for agent categorization"""

    capabilities: list[str] = field(default_factory=list)
    """List of semantically defined capabilities (Phase 21)"""


@dataclass(frozen=True)
class AgentResult:
    """Result from agent execution."""

    agent_name: str
    """Name of the agent that produced this result"""

    status: str
    """Status: 'success', 'partial', 'failure'"""

    output: dict[str, Any]
    """Output data from agent"""

    error: str | None = None
    """Error message if status is not 'success'"""

    duration_seconds: float = 0.0
    """Execution duration"""

    retries_used: int = 0
    """Number of retries actually used"""

    token_usage: dict[str, int] | None = None
    """Token usage statistics"""


class Agent:
    """
    Base class for all vo3lkr agents.

    Subclasses must implement the `_execute()` method.

    Example:
        class MyAgent(Agent):
            async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
                # Agent logic here
                return {"result": "success"}

        agent = MyAgent(AgentConfig("my_agent", "custom"))
        result = await agent.run({"input": "data"})
    """

    DEFAULT_CAPABILITIES: list[str] = []
    """Default capabilities for the agent class if not overridden in config."""

    def __init__(self, config: AgentConfig, memory: Any = None) -> None:
        """
        Initialize agent with configuration.

        Args:
            config: Agent configuration
            memory: Optional memory interface (VectorMemory)
        """
        self.config = config
        self.memory = memory
        self.logger = structlog.get_logger(agent_name=config.name)
        if _tracing_available and _tracer:
            self.tracer = _tracer
        else:
            self.tracer = None

    def get_capabilities(self) -> list[str]:
        """Return the capabilities of this agent for Phase 21 discovery."""
        return self.config.capabilities if self.config.capabilities else self.DEFAULT_CAPABILITIES

    async def run(self, input_data: dict[str, Any]) -> AgentResult:
        """
        Execute agent with retry logic and error handling.

        Args:
            input_data: Input data for agent

        Returns:
            AgentResult with status, output, and metadata
        """
        import time

        start_time = time.time()
        retries_used = 0

        # Reset token usage for this run
        from src.llm_client import token_usage_var

        token_usage_var.set({"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0})

        # Validate input
        try:
            self._validate_input(input_data)
        except Exception as e:
            return AgentResult(
                agent_name=self.config.name,
                status="failure",
                output={},
                error=f"Input validation failed: {str(e)}",
                duration_seconds=time.time() - start_time,
                retries_used=0,
            )

        # Context Injection
        if "request" in input_data:
            try:
                from src.context_provider import get_context_provider

                provider = get_context_provider()
                context = await provider.get_context(input_data["request"], limit=3)

                if context:
                    input_data["global_context"] = context
                    # Also provide a formatted version for easier prompt insertion
                    input_data["formatted_context"] = provider.format_context_for_prompt(context)

                    # Compatibility with legacy memory_context
                    if context.get("memory"):
                        input_data["memory_context"] = [
                            f"[Memory {item['score']:.2f}]: {item['content']}" for item in context["memory"]
                        ]
            except Exception as e:
                self.logger.warning(f"Global context retrieval failed: {e}")

        # Execute with retries
        for attempt in range(self.config.retries + 1):
            try:
                if self.tracer:
                    with self.tracer.start_as_current_span(f"agent.{self.config.name}") as span:
                        span.set_attribute("agent.name", self.config.name)
                        span.set_attribute("agent.type", self.config.agent_type)
                        span.set_attribute("attempt", attempt + 1)
                        output = await asyncio.wait_for(
                            self._execute(input_data),
                            timeout=self.config.timeout,
                        )

                        # Collect and record token usage while span is active
                        from src.llm_client import token_usage_var
                        from src.tracing import record_span_tokens

                        token_usage = token_usage_var.get()
                        record_span_tokens(
                            span,
                            prompt=token_usage.get("prompt_tokens", 0),
                            completion=token_usage.get("completion_tokens", 0),
                            total=token_usage.get("total_tokens", 0),
                        )
                else:
                    output = await asyncio.wait_for(
                        self._execute(input_data),
                        timeout=self.config.timeout,
                    )

                # Validate output
                self._validate_output(output)

                self.logger.info(
                    f"Agent {self.config.name} succeeded (attempt {attempt + 1}/{self.config.retries + 1})"
                )

                # Collect token usage from LLMClient context for result object
                from src.llm_client import token_usage_var

                token_usage = token_usage_var.get()

                # Memory Consolidation
                if self.memory and "request" in input_data:
                    try:
                        # Store the interaction
                        # We store the request and a summary of the action/result
                        content = f"Request: {input_data['request']}\nResult: {str(output)}"
                        self.memory.add(content, metadata={"agent": self.config.name})
                    except Exception as e:
                        self.logger.warning(f"Memory storage failed: {e}")

                return AgentResult(
                    agent_name=self.config.name,
                    status="success",
                    output=output,
                    duration_seconds=time.time() - start_time,
                    retries_used=retries_used,
                    token_usage=token_usage if token_usage["total_tokens"] > 0 else None,
                )

            except TimeoutError:
                error_msg = f"Agent execution timeout after {self.config.timeout}s"
                self.logger.warning(f"{error_msg} (attempt {attempt + 1})")
                retries_used = attempt

                if attempt < self.config.retries:
                    delay = self.config.retry_delay * (2**attempt)
                    self.logger.info(f"Retrying in {delay}s...")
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

            except Exception as e:
                error_msg = str(e)
                self.logger.warning(f"Agent error: {error_msg} (attempt {attempt + 1})")
                retries_used = attempt

                if attempt < self.config.retries:
                    delay = self.config.retry_delay * (2**attempt)
                    self.logger.info(f"Retrying in {delay}s...")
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

        # Should not reach here, but handle gracefully
        return AgentResult(
            agent_name=self.config.name,
            status="failure",
            output={},
            error="Unknown error during agent execution",
            duration_seconds=time.time() - start_time,
            retries_used=retries_used,
        )

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """
        Execute agent logic. Must be implemented by subclasses.

        Args:
            input_data: Validated input data

        Returns:
            Output data (will be validated before returning)

        Raises:
            NotImplementedError: If not overridden by subclass
        """
        raise NotImplementedError(f"Agent {self.config.name} must implement _execute()")

    def _validate_input(self, input_data: dict[str, Any]) -> None:
        """
        Validate input data. Override in subclasses for custom validation.

        Args:
            input_data: Input data to validate

        Raises:
            ValueError: If input is invalid
        """
        if not isinstance(input_data, dict):
            raise ValueError(f"Expected dict input, got {type(input_data)}")

    def _validate_output(self, output: dict[str, Any]) -> None:
        """
        Validate output data. Override in subclasses for custom validation.

        Args:
            output: Output data to validate

        Raises:
            ValueError: If output is invalid
        """
        if not isinstance(output, dict):
            raise ValueError(f"Expected dict output, got {type(output)}")


__all__ = [
    "Agent",
    "AgentConfig",
    "AgentResult",
]
