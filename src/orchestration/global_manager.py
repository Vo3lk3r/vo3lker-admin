from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from src.agent_orchestrator import AgentOrchestrator, WorkflowResult
from src.agents.base import AgentConfig
from src.agents.remote_proxy import RemoteAgentProxy
from src.config import settings
from src.governance.singularity import get_alignment_monitor
from src.llm_client import LLMClient
from src.logging_config import get_logger
from src.prompts import render

logger = get_logger(__name__)

ALLOWED_AGENT_TYPES = {
    "legal_nav",
    "LegalNavigatorAgent",
    "finance_ctrl",
    "FinanceControllerAgent",
    "devops",
    "DevOpsEngineerAgent",
    "content",
    "ContentProducerAgent",
    "funnel",
    "FunnelBuilderAgent",
    "generalist",
    "GeneralistAgent",
    "AdsManagerAgent",
    "CommunityManagerAgent",
    "RevenueIntelligenceAgent",
}

AGENT_TYPE_ALIASES = {
    "ads_manager": "AdsManagerAgent",
    "community_manager": "CommunityManagerAgent",
    "revenue_intel": "RevenueIntelligenceAgent",
}

MAX_LLM_STEPS = 25


@dataclass
class EcosystemNode:
    """Represents a repository in the global ecosystem."""

    name: str
    path: Path
    is_local: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)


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

        system_prompt = render("global_ecosystem_architect_system")
        user_prompt = render("global_ecosystem_architect_user", goal=goal, node_descriptions=node_descriptions)

        if not self.llm.is_available():
            logger.warning("LLM unavailable for node assignment. Falling back to local-only.")
            return [{"agent": "generalist", "node": "local", "task": goal}]

        try:
            response = await self.llm.generate_async(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                json_mode=True,
            )
            import json

            data = json.loads(response["content"])
            steps = data["steps"] if isinstance(data, dict) and "steps" in data else data
            if not isinstance(steps, list):
                logger.error(f"Unexpected LLM response format: {data}")
                return [{"agent": "generalist", "node": "local", "task": goal}]

            sanitized = self._sanitize_llm_steps(steps, goal)
            if not sanitized:
                logger.warning("LLM returned no valid steps after validation. Falling back to local-only.")
                return [{"agent": "generalist", "node": "local", "task": goal}]
            return sanitized
        except Exception as e:
            logger.error(f"Autonomous assignment failed: {e}")
            return [{"agent": "generalist", "node": "local", "task": goal}]

    def _sanitize_llm_steps(self, steps: list[dict[str, Any]], goal: str) -> list[dict[str, Any]]:
        """Validate and sanitize LLM-proposed steps with strict allowlists."""
        sanitized: list[dict[str, Any]] = []
        allowed_nodes = set(self.nodes.keys())

        for raw in steps[:MAX_LLM_STEPS]:
            if not isinstance(raw, dict):
                continue
            agent = raw.get("agent")
            node = raw.get("node", "local")
            task = raw.get("task", goal)

            if not isinstance(agent, str) or not agent.strip():
                continue
            agent = AGENT_TYPE_ALIASES.get(agent, agent)
            if agent not in ALLOWED_AGENT_TYPES:
                logger.warning("LLM proposed unauthorized agent", agent=agent)
                continue
            if not isinstance(node, str) or node not in allowed_nodes:
                logger.warning("LLM proposed unknown node", node=node)
                continue
            if not isinstance(task, str) or not task.strip():
                task = goal

            sanitized.append({"agent": agent, "node": node, "task": task})

        return sanitized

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
            return WorkflowResult(
                success=False,
                error=error_msg,
                agent_results={},
                execution_order=[],
                total_duration_seconds=0,
            )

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
