import asyncio
import os
import sys
from pathlib import Path

import pytest

# Add project root to sys.path
repo_root = Path(__file__).parent.parent
sys.path.append(str(repo_root))

from src.agent_orchestrator import AgentOrchestrator  # noqa: E402
from src.agents.base import Agent, AgentConfig, AgentResult  # noqa: E402


class KnowledgeAgent(Agent):
    async def run(self, input_data: dict) -> AgentResult:
        output = "VO3LK3R is a decentralized ecosystem. It uses the Model Context Protocol (MCP) to connect agents. The main developer is Volker."
        return AgentResult(agent_name=self.config.name, status="success", output=output, duration_seconds=1.0)


@pytest.mark.asyncio
async def test_phase_119():
    print("--- Testing Phase 119: Real-Time Knowledge Graph Synthesis ---")
    os.environ["VO3LK3R_DISABLE_SPECULATION"] = "1"
    os.environ["VO3LK3R_TEST_MODE"] = "1"

    orchestrator = AgentOrchestrator()

    # 1. Register a knowledge-producing agent
    orchestrator.register_agent(
        "KnowledgeAgent",
        KnowledgeAgent(AgentConfig(name="KnowledgeAgent", agent_type="helper", goal="Provide ecosystem info")),
    )

    # 2. Run the workflow
    print("\nRunning KnowledgeAgent workflow...")
    await orchestrator.run_workflow(["KnowledgeAgent"])

    # 3. Wait a bit for the background extraction task to complete
    print("Waiting for knowledge extraction...")
    await asyncio.sleep(10)

    # 4. Check the Knowledge Graph
    graph = orchestrator.knowledge_graph
    dump = graph.dump_graph()

    print("\nKnowledge Graph Dump:")
    print(f"Entities: {len(dump['entities'])}")
    print(f"Relations: {len(dump['relations'])}")

    for ent_id, ent_data in dump["entities"].items():
        print(f"  - Entity [{ent_id}]: {ent_data['label']} ({ent_data['properties'].get('name', 'N/A')})")

    for rel in dump["relations"]:
        print(f"  - Relation: {rel['source']} --({rel['type']})--> {rel['target']}")

    if len(dump["entities"]) > 0:
        print("\nSUCCESS: Knowledge Graph has been populated.")
    else:
        print("\nFAILED: Knowledge Graph is empty.")


if __name__ == "__main__":
    asyncio.run(test_phase_119())
