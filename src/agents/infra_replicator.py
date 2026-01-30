import json
import logging
import os
import platform
import sys
from pathlib import Path
from typing import Any

from src.llm_client import LLMClient
from src.prompts import render

logger = logging.getLogger(__name__)


class InfraReplicator:
    """
    PHASE 150: Autonomous Infrastructure Replicator.
    Detects current setup and enables self-replication across environments.
    """

    _instance = None

    def __new__(cls, llm: LLMClient | None = None):
        if cls._instance is None:
            cls._instance = super(InfraReplicator, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self, llm: LLMClient | None = None):
        if self._initialized:
            return
        self._initialized = True
        self.llm = llm or LLMClient()
        self.replications: list[dict[str, Any]] = []
        self.active_nodes: dict[str, dict[str, Any]] = {"primary": {"status": "healthy", "load": 0.1, "type": "master"}}
        logger.info("PHASE 150: InfraReplicator initialized.")

    def detect_environment(self) -> dict[str, Any]:
        """Phase 150: Analyzes the current host environment."""
        env_data = {
            "os": platform.system(),
            "os_release": platform.release(),
            "python_version": sys.version,
            "cwd": os.getcwd(),
            "cpu_count": os.cpu_count(),
            "environment_variables": {k: v for k, v in os.environ.items() if k.startswith("VO3LK3R_")},
            "directories": self._map_project_structure(),
        }
        logger.info("PHASE 150: Environment detection complete.")
        return env_data

    def _map_project_structure(self) -> list[str]:
        """Maps key project directories."""
        root = Path(os.getcwd())
        important_dirs = ["src", "docs", "promptops", "scripts", "governance"]
        found = []
        for d in important_dirs:
            if (root / d).exists():
                found.append(d)
        return found

    async def generate_replication_manifest(self) -> str:
        """Phase 150: Generates a JSON manifest for replication."""
        env = self.detect_environment()
        manifest = {
            "version": "1.0",
            "phase": "150",
            "timestamp": os.getenv("VO3LK3R_CURRENT_TIME", "2026-01-30"),
            "source_environment": env,
            "dependencies": self._extract_dependencies(),
        }
        manifest_path = Path("docs/replication_manifest.json")
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        logger.info(f"PHASE 150: Replication manifest generated at {manifest_path}")
        return str(manifest_path)

    def _extract_dependencies(self) -> list[str]:
        """Extracts dependencies from requirements.txt if it exists."""
        req_file = Path("requirements.txt")
        if req_file.exists():
            return [
                line.strip() for line in req_file.read_text().splitlines() if line.strip() and not line.startswith("#")
            ]
        return []

    async def propose_replication_plan(self, target_os: str = "linux") -> str:
        """Phase 150: Uses LLM to generate a setup script for a target environment."""
        manifest_path = Path("docs/replication_manifest.json")
        if not manifest_path.exists():
            await self.generate_replication_manifest()

        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

        prompt = render("infra_replication_plan", target_os=target_os, manifest=json.dumps(manifest, indent=2))

        response = await self.llm.generate_async(
            system_prompt="You are VO3LK3R_INFRA_REPLICATOR (Phase 150).", user_prompt=prompt
        )
        plan = response.get("content", "")
        logger.info(f"PHASE 150: Replication plan for {target_os} proposed.")
        return plan

    def suggest_replication(self, infra_type: str, details: dict[str, Any], requester: str) -> str:
        """
        Suggest a new infrastructure component.
        """
        replication_id = f"infra_{len(self.replications) + 1}"
        suggestion = {
            "id": replication_id,
            "type": infra_type,
            "details": details,
            "requester": requester,
            "status": "pending",
            "timestamp": os.getenv("VO3LK3R_CURRENT_TIME", "2026-01-30"),
        }
        self.replications.append(suggestion)
        logger.info(f"PHASE 150: Infrastructure replication suggested by '{requester}': {infra_type}")
        return replication_id

    async def auto_scale_check(self, current_load: float):
        """
        PHASE 150: Check if load exceeds threshold and trigger replication if necessary.
        """
        LOAD_THRESHOLD = 0.85
        if current_load > LOAD_THRESHOLD:
            logger.warning(f"PHASE 150: Load threshold exceeded ({current_load:.2f}). Triggering auto-replication.")
            details = {"node_id": f"node_{len(self.active_nodes) + 1}", "type": "agent_worker", "target_load": 0.0}
            rep_id = self.suggest_replication("agent_node", details, "InfraReplicator_AutoScale")
            await self.execute_replication(rep_id)

    async def execute_replication(self, replication_id: str) -> bool:
        """
        Execute a suggested infrastructure replication.
        """
        suggestion = next((r for r in self.replications if r["id"] == replication_id), None)
        if not suggestion:
            logger.error(f"PHASE 150: Replication ID '{replication_id}' not found.")
            return False

        infra_type = suggestion["type"]
        details = suggestion["details"]

        try:
            if infra_type == "directory":
                path = Path(details.get("path"))
                path.mkdir(parents=True, exist_ok=True)
                logger.info(f"PHASE 150: Created directory: {path}")
            elif infra_type == "config_placeholder":
                path = Path(details.get("path"))
                path.parent.mkdir(parents=True, exist_ok=True)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(f"# PHASE 150: Placeholder config for {details.get('name', 'unknown')}\n")
                logger.info(f"PHASE 150: Created config placeholder: {path}")
            elif infra_type == "agent_node":
                node_id = details.get("node_id", f"node_{len(self.active_nodes) + 1}")
                self.active_nodes[node_id] = {
                    "status": "provisioning",
                    "type": details.get("type", "worker"),
                    "load": 0.0,
                }
                # Simulate provisioning delay
                import asyncio

                await asyncio.sleep(0.1)
                self.active_nodes[node_id]["status"] = "healthy"
                logger.info(f"PHASE 150: Successfully replicated agent node: {node_id}")
            else:
                logger.warning(f"PHASE 150: Unsupported infra type: {infra_type}")
                return False

            suggestion["status"] = "executed"
            return True
        except Exception as e:
            logger.error(f"PHASE 150: Error executing replication: {e}")
            suggestion["status"] = "failed"
            return False

    def get_health_report(self) -> dict[str, Any]:
        """
        Returns a report of all active nodes and their status.
        """
        return {
            "node_count": len(self.active_nodes),
            "nodes": self.active_nodes,
            "replications_count": len(self.replications),
        }


def get_infra_replicator() -> InfraReplicator:
    return InfraReplicator()
