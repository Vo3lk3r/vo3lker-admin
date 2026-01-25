from pathlib import Path
from typing import Any

from src.config import settings
from src.logging_config import get_logger
from src.memory.federated_manager import get_federated_memory_manager
from src.ssot_csv import read_register

logger = get_logger(__name__)


class GlobalContextProvider:
    """
    Provides aggregated context from across the entire project and federated repositories.
    """

    def __init__(self):
        self.memory = get_federated_memory_manager()

    async def get_context(self, query: str, limit: int = 5) -> dict[str, Any]:
        """
        Gather context from memory, SSOT registers, and environment.
        """
        context = {
            "memory": [],
            "registers": {},
            "environment": {
                "current_repo": str(settings.repo_root),
                "federated_repos": [str(p) for p in settings.federated_repos],
                "timestamp": Path().resolve().name,  # Placeholder for more info
            },
        }

        # 1. Memory Context (Federated)
        try:
            mem_items = self.memory.search(query, limit=limit)
            context["memory"] = [
                {"content": item.content, "score": item.score, "metadata": item.metadata} for item in mem_items
            ]
        except Exception as e:
            logger.warning(f"Failed to fetch memory context: {e}")

        # 2. SSOT Register Context (Local for now, could be extended)
        try:
            # Check for tasks and legal cases as common context
            tasks = read_register(settings.ssot_root, "tasks")
            context["registers"]["active_tasks"] = [t for t in tasks if t.get("status") == "in_progress"][:3]

            legal_cases = read_register(settings.ssot_root, "legal_cases")
            # If query contains a Case ID, prioritize that
            import re

            case_match = re.search(r"\b([A-Z]{3,}-\d{3})\b", query)
            if case_match:
                case_id = case_match.group(1)
                context["registers"]["matched_case"] = next((c for c in legal_cases if c.get("id") == case_id), None)
        except Exception as e:
            logger.warning(f"Failed to fetch register context: {e}")

        return context

    def format_context_for_prompt(self, context: dict[str, Any]) -> str:
        """
        Convert context dict into a readable string for LLM prompts.
        """
        parts = ["### GLOBAL CONTEXT ###"]

        # Memory
        if context["memory"]:
            parts.append("\nRelevant Memories (Cross-Project):")
            for i, item in enumerate(context["memory"]):
                repo = item["metadata"].get("repo", "local")
                parts.append(f"[{i+1}] (Repo: {repo}, Score: {item['score']:.2f}): {item['content']}")

        # Registers
        if context["registers"]:
            parts.append("\nSystem State (Local):")
            if "active_tasks" in context["registers"] and context["registers"]["active_tasks"]:
                tasks = [t.get("title") for t in context["registers"]["active_tasks"]]
                parts.append(f"- Active Tasks: {', '.join(tasks)}")
            if "matched_case" in context["registers"] and context["registers"]["matched_case"]:
                case = context["registers"]["matched_case"]
                parts.append(f"- Matched Case: {case.get('id')} ({case.get('status')})")

        # Environment
        parts.append(f"\nEnvironment: Repo {context['environment']['current_repo']}")

        return "\n".join(parts)


# Singleton
_GLOBAL_CONTEXT_PROVIDER = None


def get_context_provider() -> GlobalContextProvider:
    global _GLOBAL_CONTEXT_PROVIDER
    if _GLOBAL_CONTEXT_PROVIDER is None:
        _GLOBAL_CONTEXT_PROVIDER = GlobalContextProvider()
    return _GLOBAL_CONTEXT_PROVIDER
