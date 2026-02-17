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
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

try:
    import structlog
except ImportError:
    structlog = None

from src import llm_client
from src.analytics.trace_manager import trace_manager
from src.logging_config import get_logger
from src.shared_state import get_shared_state_manager
from src.utils.dependency_manager import validate_agent_dependencies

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

    nas_metadata: dict[str, Any] = field(default_factory=dict)
    """PHASE 146: Metadata from Neural Architecture Search (model, strategy, etc.)"""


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

    routing_info: dict[str, Any] | None = None
    """PHASE 125: Latency-aware routing info (tier, model, latency)"""


class Agent:
    """
    Base class for all vo3lkr agents.

    Subclasses must implement the `_execute()` method.

    Example:
        class MyAgent(Agent):
            async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
                return {"result": "success"}

        agent = MyAgent(AgentConfig("my_agent", "custom"))
        result = await agent.run({"input": "data"})
    """

    async def _on_failure_hook(
        self, error: Exception, input_data: dict[str, Any], attempt: int
    ) -> dict[str, Any] | None:
        """
        Phase 86: Self-Correction Engine Hook.
        Override this to modify input_data or state before the next retry attempt.
        Returns modified input_data or None to continue with original.
        """
        return None

    DEFAULT_CAPABILITIES: list[str] = []
    """Default capabilities for the agent class if not overridden in config."""

    REQUIRED_DEPENDENCIES: dict[str, list[str]] = {}
    """Modules and symbols required for this agent to function."""

    def __init__(self, config: AgentConfig, memory: Any = None) -> None:
        """
        Initialize agent with configuration.

        Args:
            config: Agent configuration
            memory: Optional memory interface (MemoryInterface)
        """
        self.config = config
        self.memory = memory
        if structlog:
            self.logger = structlog.get_logger(agent_name=config.name)
        else:
            self.logger = get_logger(config.name)
        if _tracing_available and _tracer:
            self.tracer = _tracer
        else:
            self.tracer = None

    def get_capabilities(self) -> list[str]:
        """Return the capabilities of this agent for Phase 21 discovery."""
        return self.config.capabilities if self.config.capabilities else self.DEFAULT_CAPABILITIES

    async def _log_intention(self, input_data: dict[str, Any]) -> None:
        """PHASE 156: Logs agent intention to shared state for better swarm cooperation."""
        try:
            sm = get_shared_state_manager()
            intention = {
                "agent": self.config.name,
                "type": self.config.agent_type,
                "goal": self.config.goal,
                "timestamp": datetime.now().isoformat(),
                "status": "starting",
                "brief": str(input_data.get("request", input_data.get("action", "Processing...")))[:100],
            }
            # Log to a global intentions blackboard
            await sm.patch("swarm.intentions", {self.config.name: intention})
        except Exception as e:
            self.logger.debug(f"Failed to log intention: {e}")

    async def run(self, input_data: dict[str, Any]) -> AgentResult:
        """
        Execute agent with retry logic and error handling.

        Args:
            input_data: Input data for agent

        Returns:
            AgentResult with status, output, and metadata
        """
        start_time = time.time()
        retries_used = 0

        # Reset token usage for this run
        try:
            from src.llm_client import token_usage_var

            # VO3LK3R_SETUP_EXPERT: Use a safer check and reset pattern
            current_val = token_usage_var.get()
            self.logger.info(f"DEBUG: token_usage_var current value: {current_val} (Type: {type(current_val)})")

            # If it's not a dict, reset it immediately to prevent AttributeError
            if current_val is None or not isinstance(current_val, dict):
                token_usage_var.set({"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0})
            else:
                # Even if it is a dict, we reset it for a fresh run
                token_usage_var.set({"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0})

        except (AttributeError, ImportError) as e:
            self.logger.error(f"DEBUG: Failed to set token_usage_var: {e}")
            # Non-critical failure, we don't raise here to allow agent execution
        except Exception as e:
            self.logger.error(f"DEBUG: Unexpected error resetting token_usage_var: {e}")
        # routing_info_var will be set by LLMClient.generate_async if called

        # Phase 55: Dependency Validation
        if self.REQUIRED_DEPENDENCIES and not validate_agent_dependencies(
            self.__class__.__name__, self.REQUIRED_DEPENDENCIES
        ):
            return AgentResult(
                agent_name=self.config.name,
                status="failure",
                output={},
                error=f"Dependency validation failed for {self.__class__.__name__}",
                duration_seconds=time.time() - start_time,
                retries_used=0,
            )

        # PHASE 22: Start CoT Trace
        _trace_id = trace_manager.start_trace(self.config.name, input_data)

        # PHASE 156: Log Intention for Swarm Cooperation
        await self._log_intention(input_data)

        try:
            # Validate input
            try:
                self._validate_input(input_data)
            except Exception as e:
                result = AgentResult(
                    agent_name=self.config.name,
                    status="failure",
                    output={},
                    error=f"Input validation failed: {str(e)}",
                    duration_seconds=time.time() - start_time,
                    retries_used=0,
                )
                trace_manager.complete_trace(output_data={}, status="failure", error=str(e))
                return result

            # Context Injection
            if "request" in input_data:
                try:
                    from src.context_provider import get_context_provider

                    self.logger.info(f"DEBUG [{self.config.name}]: Starting global context retrieval...")
                    provider = get_context_provider()
                    context = await provider.get_context(input_data["request"], limit=3, agent_name=self.config.name)
                    self.logger.info(f"DEBUG [{self.config.name}]: Global context retrieval finished.")

                    if context:
                        input_data["global_context"] = context
                        # Also provide a formatted version for easier prompt insertion
                        input_data["formatted_context"] = provider.format_context_for_prompt(context)

                        # Compatibility with legacy memory_context
                        if context.get("memory"):
                            new_memories = [
                                f"[Memory {item['score']:.2f}]: {item['content']}" for item in context["memory"]
                            ]
                            if "memory_context" in input_data:
                                # Merge, preserving existing ones
                                existing = input_data["memory_context"]
                                if isinstance(existing, list):
                                    input_data["memory_context"] = existing + new_memories
                                else:
                                    input_data["memory_context"] = [str(existing)] + new_memories
                            else:
                                input_data["memory_context"] = new_memories
                except Exception as e:
                    self.logger.warning(f"Global context retrieval failed: {e}")

            # Execute with retries
            output = None
            final_error = None
            retries_used = 0

            for attempt in range(self.config.retries + 1):
                retries_used = attempt
                try:
                    self.logger.info(f"DEBUG [{self.config.name}]: Starting _execute attempt {attempt + 1}...")
                    trace_manager.add_step("reasoning", f"Starting execution attempt {attempt + 1}")
                    if self.tracer:
                        with self.tracer.start_as_current_span(f"agent.{self.config.name}") as span:
                            span.set_attribute("agent.name", self.config.name)
                            span.set_attribute("agent.type", self.config.agent_type)
                            span.set_attribute("attempt", attempt + 1)
                            output = await asyncio.wait_for(
                                self._execute(input_data),
                                timeout=self.config.timeout,
                            )
                            self.logger.info(f"DEBUG [{self.config.name}]: _execute finished.")

                            # Collect and record token usage while span is active
                            from src.tracing import record_span_tokens

                            token_usage = llm_client.token_usage_var.get()
                            record_span_tokens(
                                span,
                                prompt=token_usage.get("prompt_tokens", 0),
                                completion=token_usage.get("completion_tokens", 0),
                                total=token_usage.get("total_tokens", 0),
                            )
                    else:
                        self.logger.info(f"DEBUG [{self.config.name}]: Calling _execute (no tracer)...")
                        output = await asyncio.wait_for(
                            self._execute(input_data),
                            timeout=self.config.timeout,
                        )
                        self.logger.info(f"DEBUG [{self.config.name}]: _execute (no tracer) finished.")

                    # Validate output
                    self._validate_output(output)

                    self.logger.info(
                        f"Agent {self.config.name} succeeded (attempt {attempt + 1}/{self.config.retries + 1})"
                    )

                    # If we reached here, execution was successful
                    break

                except Exception as e:
                    final_error = str(e)
                    self.logger.error(f"Agent {self.config.name} failed (attempt {attempt + 1}): {e}")
                    trace_manager.add_step("error", f"Attempt {attempt + 1} failed: {str(e)}")

                    if attempt < self.config.retries:
                        # Exponential backoff
                        delay = self.config.retry_delay * (2**attempt)
                        await asyncio.sleep(delay)

                        # Call failure hook for self-correction
                        new_input = await self._on_failure_hook(e, input_data, attempt)
                        if new_input:
                            input_data = new_input
                    else:
                        # All retries failed
                        trace_manager.complete_trace(output_data={}, status="failure", error=final_error)

                        # PHASE 156: Update intention to failed
                        try:
                            sm = get_shared_state_manager()
                            await sm.patch(
                                "swarm.intentions",
                                {
                                    self.config.name: {
                                        "status": "failed",
                                        "error": final_error,
                                        "timestamp": datetime.now().isoformat(),
                                    }
                                },
                            )
                        except Exception:
                            pass

                        return AgentResult(
                            agent_name=self.config.name,
                            status="failure",
                            output={},
                            error=final_error,
                            duration_seconds=time.time() - start_time,
                            retries_used=retries_used,
                        )

            # Post-execution success logic
            token_usage = llm_client.token_usage_var.get()
            self.logger.info(f"DEBUG: Agent {self.config.name} collected token_usage: {token_usage}")
            routing_info = llm_client.routing_info_var.get()

            # PHASE 22: Complete CoT Trace
            trace_manager.complete_trace(output_data=output, status="success")

            # Memory Consolidation
            if self.memory and "request" in input_data:
                try:
                    # Store the interaction
                    content = f"Request: {input_data['request']}\nResult: {str(output)}"
                    self.memory.add(content, metadata={"agent": self.config.name})
                except Exception as e:
                    self.logger.warning(f"Memory storage failed: {e}")

            # PHASE 156: Update intention to completed
            try:
                sm = get_shared_state_manager()
                await sm.patch(
                    "swarm.intentions",
                    {self.config.name: {"status": "completed", "timestamp": datetime.now().isoformat()}},
                )
            except Exception:
                pass

            return AgentResult(
                agent_name=self.config.name,
                status="success",
                output=output,
                duration_seconds=time.time() - start_time,
                retries_used=retries_used,
                token_usage=token_usage,
                routing_info=routing_info,
            )
        except Exception as e:
            self.logger.error(f"Unhandled error in agent {self.config.name}: {e}")
            trace_manager.complete_trace(output_data={}, status="failure", error=str(e))
            return AgentResult(
                agent_name=self.config.name,
                status="failure",
                output={},
                error=str(e),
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
