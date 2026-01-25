import asyncio

import pytest
from opentelemetry import trace

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import Agent, AgentConfig, AgentResult
from src.tracing import get_correlation_id, inject_context, setup_tracing


class MockAgent(Agent):
    async def run(self, state):
        # Access correlation ID during execution
        corr_id = get_correlation_id()
        return AgentResult(
            agent_name=self.config.name,
            status="success",
            output={"correlation_id": corr_id},
            duration_seconds=0.1,
            token_usage={"total_tokens": 100},
        )


@pytest.mark.asyncio
async def test_distributed_tracing_propagation():
    # 1. Setup tracing
    setup_tracing(service_name="test-tracing")
    tracer = trace.get_tracer(__name__)

    orchestrator = AgentOrchestrator()
    orchestrator.register_agent("agent1", MockAgent(AgentConfig(name="agent1", agent_type="mock")))

    # 2. Start a root span (simulating a calling process)
    with tracer.start_as_current_span("root_operation") as root_span:
        root_trace_id = f"{root_span.get_span_context().trace_id:032x}"

        # 3. Inject context into a carrier
        carrier = {}
        inject_context(carrier)

        # 4. Run workflow with injected context
        result = await orchestrator.run_workflow(workflow=["agent1"], context_carrier=carrier)

        # 5. Verify results
        assert result.success
        agent_corr_id = result.agent_results["agent1"].output["correlation_id"]

        # The agent should have the same trace ID as the root span
        assert agent_corr_id == root_trace_id
        print(f"Verified: Root Trace ID {root_trace_id} propagated to Agent")


if __name__ == "__main__":
    asyncio.run(test_distributed_tracing_propagation())
