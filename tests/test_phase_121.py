import asyncio
import sys
from pathlib import Path

# Add project root to sys.path
repo_root = Path(__file__).parent.parent
sys.path.append(str(repo_root))

from src.agent_orchestrator import AgentOrchestrator  # noqa: E402
from src.agents.base import Agent, AgentConfig  # noqa: E402


class DummyAgent(Agent):
    async def run(self, context: str):
        return {"status": "success"}


async def test_phase_121():
    print("--- Testing Phase 121: Visual Workflow Debugging ---")
    orchestrator = AgentOrchestrator()

    # Register some agents with dependencies
    orchestrator.register_agent(
        "DataCollector", DummyAgent(AgentConfig(name="DataCollector", agent_type="collector", goal="Collect data"))
    )
    orchestrator.register_agent(
        "Processor",
        DummyAgent(AgentConfig(name="Processor", agent_type="processor", goal="Process data")),
        depends_on=["DataCollector"],
    )
    orchestrator.register_agent(
        "CriticalAuditor",
        DummyAgent(AgentConfig(name="CriticalAuditor", agent_type="auditor", goal="Audit results")),
        depends_on=["Processor"],
    )

    # Set critical status for auditor
    orchestrator._agents["CriticalAuditor"].requires_approval = True

    # Export graph
    output_file = "workflow_graph.mmd"
    mermaid_code = orchestrator.export_workflow_graph(output_file)

    print("Generated Mermaid Code:")
    print(mermaid_code)

    if (
        "graph TD" in mermaid_code
        and "DataCollector --> Processor" in mermaid_code
        and "CriticalAuditor" in mermaid_code
    ):
        print(f"SUCCESS: Mermaid graph generated and saved to {output_file}")
    else:
        print("FAILED: Mermaid graph generation failed.")


if __name__ == "__main__":
    asyncio.run(test_phase_121())
