from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from src.agent_orchestrator import AgentOrchestrator, WorkflowResult
from src.agents.base import Agent, AgentConfig
from src.config import settings
from src.logging_config import get_logger

logger = get_logger(__name__)

from src.governance.singularity import get_alignment_monitor
from src.llm_client import LLMClient


@dataclass
class EcosystemNode:
    """Represents a repository in the global ecosystem."""

    name: str
    path: Path
    is_local: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)


class RemoteAgentProxy(Agent):
    """
    Proxy for an agent located in another repository.
    Phase 24: Global Ecosystem Orchestration.
    """

    def __init__(self, config: AgentConfig, repo_path: Path):
        super().__init__(config)
        self.repo_path = repo_path
        self.logger = get_logger(f"RemoteAgentProxy:{config.name}")

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """
        Executes the agent in the remote repository via CLI.
        """
        self.logger.info(f"Executing remote agent '{self.config.name}' in {self.repo_path}")

        # In a real distributed system, this would be an MCP/API call.
        # For local ecosystem, we use subprocess to trigger the remote repo's orchestration.

        import json

        input_json = json.dumps(input_data)

        # Command to run the agent in the remote repo
        # We assume the remote repo has a similar structure and a CLI entry point
        cmd = ["python", "-m", "src.agent_orchestrator", "--run-single-agent", self.config.name, "--input", input_json]

        try:
            # We use asyncio.create_subprocess_exec for non-blocking execution
            process = await asyncio.create_subprocess_exec(
                *cmd, cwd=str(self.repo_path), stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await process.communicate()

            if process.returncode == 0:
                result_data = json.loads(stdout.decode())
                return result_data
            else:
                error_msg = stderr.decode() or "Unknown remote error"
                self.logger.error(f"Remote agent execution failed: {error_msg}")
                return {"status": "failure", "error": error_msg}

        except Exception as e:
            self.logger.exception(f"Failed to trigger remote agent: {e}")
            return {"status": "failure", "error": str(e)}


class GlobalWorkflowManager:
    """
    Orchestrates workflows across multiple repositories (Ecosystem Nodes).
    Phase 24: Global Ecosystem Orchestration.
    """

    def __init__(self):
        self.nodes: dict[str, EcosystemNode] = {}
        self.local_orchestrator = AgentOrchestrator()
        self.llm = LLMClient()
        self._initialize_nodes()

    async def decompose_and_assign(self, goal: str) -> list[dict[str, Any]]:
        """
        Phase 27: Autonomous Node Assignment.
        Uses LLM to decide which sub-tasks should run on which node.
        """
        logger.info(f"Autonomously decomposing goal and assigning nodes: {goal}")

        node_descriptions = "\n".join(
            [
                f"- {name} (Path: {node.path}, Type: {'Local' if node.is_local else 'Remote'})"
                for name, node in self.nodes.items()
            ]
        )

        prompt = f"""
        Decompose the following goal into steps and assign each step to the most suitable repository (node) in our ecosystem.

        Goal: {goal}

        Available Nodes:
        {node_descriptions}

        Rules:
        1. Prefer 'local' for general orchestration and coordination.
        2. Assign domain-specific tasks to nodes if their path indicates a specialty (e.g., 'finance', 'legal').
        3. Ensure steps are logical and have clear agent types.

        Output Format (JSON only):
        [
            {{"agent": "agent_type", "node": "node_name", "task": "specific instruction"}}
        ]
        """

        if not self.llm.is_available():
            logger.warning("LLM unavailable for node assignment. Falling back to local-only.")
            return [{"agent": "generalist", "node": "local", "task": goal}]

        try:
            response = await self.llm.generate_async(
                system_prompt="You are the Global Ecosystem Architect. Optimize for efficiency and domain expertise.",
                user_prompt=prompt,
                json_mode=True,
            )
            import json

            steps = json.loads(response["content"])
            return steps
        except Exception as e:
            logger.error(f"Autonomous assignment failed: {e}")
            return [{"agent": "generalist", "node": "local", "task": goal}]

    def _initialize_nodes(self):
        """Register local and federated repos as nodes."""
        # Local Node
        self.nodes["local"] = EcosystemNode(name="local", path=settings.repo_root, is_local=True)

        # Federated Nodes
        for repo_path in settings.federated_repos:
            name = repo_path.name
            self.nodes[name] = EcosystemNode(name=name, path=repo_path, is_local=False)
            logger.info(f"Registered ecosystem node: {name} at {repo_path}")

    async def run_global_workflow(
        self, steps: list[dict[str, Any]], initial_state: dict[str, Any] | None = None
    ) -> WorkflowResult:
        """
        Executes a workflow where steps can target different nodes.
        Phase 30: Singularity Equilibrium - includes Safety Interlock.
        """
        monitor = get_alignment_monitor()
        metrics = monitor.get_drift_metrics()

        if metrics["status"] == "danger":
            error_msg = f"SAFETY INTERLOCK ACTIVE: Alignment score ({metrics['avg_alignment']:.2f}) below threshold!"
            logger.error(error_msg)
            return WorkflowResult(success=False, error=error_msg, agent_results={}, total_duration_seconds=0)

        logger.info(f"Starting global workflow with {len(steps)} steps")

        # Create a temporary orchestrator for this global run
        # We populate it with RemoteAgentProxies for remote steps
        global_orchestrator = AgentOrchestrator()

        workflow_agents = []

        for i, step in enumerate(steps):
            agent_name = step["agent"]
            node_name = step.get("node", "local")

            # Unique ID for this step in the orchestrator
            step_id = f"{node_name}_{agent_name}_{i}"
            workflow_agents.append(step_id)

            if node_name == "local":
                # Use local agent (needs to be registered in global_orchestrator)
                # For simplicity, we synthesize it here
                agent_instance = self.local_orchestrator._synthesize_agent(step_id, agent_name)
                global_orchestrator.register_agent(step_id, agent_instance)
            else:
                # Use remote proxy
                node = self.nodes.get(node_name)
                if not node:
                    raise ValueError(f"Unknown ecosystem node: {node_name}")

                proxy = RemoteAgentProxy(AgentConfig(name=step_id, agent_type=agent_name), repo_path=node.path)
                global_orchestrator.register_agent(step_id, proxy)

        # Run the workflow
        return await global_orchestrator.run_workflow(workflow=workflow_agents, initial_state=initial_state)
