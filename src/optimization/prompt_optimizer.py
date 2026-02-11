"""
Prompt Optimizer - Phase 23: Recursive Self-Evolution.
Analyzes agent performance and automatically refines prompt templates.
"""

import json
import shutil
from datetime import datetime
from typing import Any

from src.llm_client import LLMClient
from src.logging_config import get_logger
from src.prompts import _get_prompts_file, render

logger = get_logger(__name__)


class PromptOptimizer:
    """
    Orchestrates the self-evolution of agent prompts.
    """

    def __init__(self, llm: LLMClient | None = None):
        self.llm = llm or LLMClient()
        self.prompts_file = _get_prompts_file()

    async def optimize_agent_prompt(self, agent_name: str, feedback: str) -> dict[str, Any] | None:
        """
        Runs the LLM-based prompt engineering to improve a specific prompt.
        """
        logger.info(f"Optimizing prompt for agent: {agent_name}")

        # 1. Get current prompt
        current_prompts = self._load_prompts()
        prompt_entry = next(
            (p for p in current_prompts if p.get("id") == agent_name or p.get("name") == agent_name), None
        )

        if not prompt_entry:
            # Try to find by type or name matching
            logger.warning(f"No prompt entry found for {agent_name}")
            return None

        current_text = str(prompt_entry.get("text", ""))

        # 2. Render the meta-prompt for optimization
        try:
            meta_prompt = render(
                "prompt_optimization_engineer", agent_name=agent_name, current_prompt=current_text, feedback=feedback
            )

            if not self.llm.is_available():
                logger.error("LLM unavailable for prompt optimization")
                return None

            response = await self.llm.generate_async(
                system_prompt=render("recursive_self_optimization_system"),
                user_prompt=meta_prompt,
                max_tokens=1000,
                json_mode=True,
            )

            content = response.get("content", "") if isinstance(response, dict) else str(response)
            suggestion = json.loads(content)
            if not isinstance(suggestion, dict):
                logger.error(f"Optimization response is not an object for {agent_name}")
                return None
            logger.info(f"Optimization suggestion received for {agent_name}")
            return suggestion

        except Exception as e:
            logger.error(f"Prompt optimization failed for {agent_name}: {e}")
            return None

    def apply_optimization(self, prompt_id: str, new_prompt_text: str) -> bool:
        """
        Applies the optimized prompt to prompts.json with backup and versioning.
        """
        try:
            # 1. Create backup
            backup_path = self.prompts_file.parent / f"prompts.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            shutil.copy2(self.prompts_file, backup_path)
            logger.info(f"Created backup of prompts at {backup_path}")

            # 2. Update memory cache and file
            data = json.loads(self.prompts_file.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                logger.error("Invalid prompts format: root must be an object")
                return False
            prompts = data.get("prompts", [])
            if not isinstance(prompts, list):
                logger.error("Invalid prompts format: 'prompts' must be a list")
                return False
            updated = False
            for p in prompts:
                if not isinstance(p, dict):
                    continue
                if p.get("id") == prompt_id:
                    # Versioning & History
                    metadata = p.get("metadata", {})
                    if not isinstance(metadata, dict):
                        metadata = {}
                    old_version = metadata.get("version", "1.0")
                    old_text = p.get("text", "")

                    # Increment version
                    try:
                        major, minor = map(int, old_version.split("."))
                        new_version = f"{major}.{minor + 1}"
                    except Exception:
                        new_version = "1.1"

                    # Add to history
                    history = metadata.get("history", [])
                    if not isinstance(history, list):
                        history = []
                    history.append(
                        {
                            "version": old_version,
                            "text": old_text,
                            "applied_at": datetime.now().isoformat(),
                            "reason": "recursive_evolution",
                        }
                    )

                    # Update prompt
                    p["text"] = new_prompt_text
                    metadata["version"] = new_version
                    metadata["history"] = history
                    p["metadata"] = metadata

                    updated = True
                    break

            if updated:
                self.prompts_file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
                logger.info(f"Successfully updated prompt '{prompt_id}' to version {new_version} in prompts.json")
                return True
            else:
                logger.warning(f"Prompt ID '{prompt_id}' not found in prompts.json")
                return False

        except Exception as e:
            logger.error(f"Failed to apply prompt optimization: {e}")
            return False

    def _load_prompts(self) -> list[dict[str, Any]]:
        """Helper to load current prompts."""
        if not self.prompts_file.exists():
            return []
        try:
            data = json.loads(self.prompts_file.read_text(encoding="utf-8"))
            return data.get("prompts", [])
        except Exception:
            return []
