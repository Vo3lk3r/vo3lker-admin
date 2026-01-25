from datetime import datetime

import structlog
import yaml
from fastapi import APIRouter, HTTPException

from src.config import settings

router = APIRouter(prefix="/agents", tags=["agents"])
logger = structlog.get_logger("dashboard-backend")


@router.get("/")
def get_agents():
    """Get list of configured agents and their status."""

    try:
        config_path = settings.repo_root / "meta_governor_config.yaml"
        if not config_path.exists():
            return {"error": "Config not found", "path": str(config_path)}

        with open(config_path, encoding="utf-8") as f:
            config = yaml.safe_load(f)

        agents = set()
        routing_map = config.get("routing", {}).get("map", {})
        fallback = config.get("routing", {}).get("fallback", [])
        categories = config.get("routing", {}).get("categories", {})

        for _cat, agent_list_item in routing_map.items():
            if isinstance(agent_list_item, list):
                for agent in agent_list_item:
                    agents.add(agent)
            else:
                agents.add(agent_list_item)

        for agent in fallback:
            agents.add(agent)

        for _cat, cat_info in categories.items():
            if "agent" in cat_info:
                agents.add(cat_info["agent"])

        # Also add from the 'agents' section if it exists
        if "agents" in config:
            for agent_name in config["agents"]:
                agents.add(agent_name)

        agent_list = []
        now = datetime.now()

        for agent_name in sorted(agents):
            status = "idle"
            last_active = None

            # Heuristics for status
            # 1. Autopilot: Check output reports
            if "autopilot" in agent_name.lower():
                reports = list(settings.repo_root.glob("output/report_*.txt"))
                if reports:
                    latest = max(reports, key=lambda f: f.stat().st_mtime)
                    last_active = datetime.fromtimestamp(latest.stat().st_mtime)

            # 2. Compliance: Check audit logs or manifests
            elif "compliance" in agent_name.lower():
                manifests = list(settings.repo_root.glob("output/*.manifest.json"))
                if manifests:
                    latest = max(manifests, key=lambda f: f.stat().st_mtime)
                    last_active = datetime.fromtimestamp(latest.stat().st_mtime)

            # 3. Evaluation: Check results
            elif "eval" in agent_name.lower():
                results = list(settings.repo_root.glob("eval/results/*.json"))
                if results:
                    latest = max(results, key=lambda f: f.stat().st_mtime)
                    last_active = datetime.fromtimestamp(latest.stat().st_mtime)

            # Determine status based on recency (e.g., active if < 1 hour ago)
            if last_active:
                delta = now - last_active
                if delta.total_seconds() < 3600:  # 1 hour
                    status = "active"
                last_active_str = last_active.isoformat()
            else:
                last_active_str = "never"

            # Fetch extra metrics from orchestrator state (if available)
            # For now, we return placeholders or extract from logs/traces if implemented
            token_usage = 0
            retries = 0

            agent_list.append(
                {
                    "name": agent_name,
                    "status": status,
                    "last_active": last_active_str,
                    "metrics": {"token_usage": token_usage, "retries": retries},
                }
            )

        return agent_list

    except Exception as e:
        logger.error("failed_to_load_agents", error=str(e))
        raise HTTPException(status_code=500, detail=str(e)) from e
