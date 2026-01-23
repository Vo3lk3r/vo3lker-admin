"""
Runtime prompt loader and renderer for Vo3lk3r agents.
Wraps the promptops/prompts.json definitions.
"""

import json
from pathlib import Path
from typing import Any

from src.config import settings
from src.tracing import trace_operation

# Singleton cache
_PROMPTS_CACHE: dict[str, dict[str, Any]] = {}


def _get_prompts_file() -> Path:
    """Resolve path to prompts.json relative to project root."""
    return settings.repo_root / "promptops" / "prompts.json"


def _load_cache() -> None:
    """Load prompts into cache if empty."""
    if _PROMPTS_CACHE:
        return

    path = _get_prompts_file()

    with trace_operation("prompts.load_cache", {"path": str(path)}):
        if not path.exists():
            raise FileNotFoundError(f"Prompts file not found at {path}")

        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            for p in data.get("prompts", []):
                if "id" in p:
                    _PROMPTS_CACHE[p["id"]] = p
        except Exception as e:
            raise RuntimeError(f"Failed to load prompts from {path}: {e}") from e


def get_template(prompt_id: str) -> str:
    """
    Retrieve raw template text by ID.

    Args:
        prompt_id: The ID of the prompt (e.g. 'content_hook_generator')

    Returns:
        The raw template string.

    Raises:
        KeyError: If prompt_id is not found.
    """
    _load_cache()
    if prompt_id not in _PROMPTS_CACHE:
        raise KeyError(f"Prompt ID '{prompt_id}' not found in registry")

    return _PROMPTS_CACHE[prompt_id]["text"]


def render(prompt_id: str, **kwargs: str) -> str:
    """
    Render a prompt template with variables.

    Variables in template should be in [KEY] format.
    Pass keys as kwargs (case-insensitive mapping attempted).

    Example:
        render("content_hook_generator", topic="AI Agents")
    """
    with trace_operation("prompts.render", {"prompt_id": prompt_id, "vars": list(kwargs.keys())}):
        template = get_template(prompt_id)

        # Simple replacement strategy
        # 1. Direct replacement of [KEY] with value
        result = template

        for key, value in kwargs.items():
            # Try UPPERCASE key first (convention)
            placeholder = f"[{key.upper()}]"
            if placeholder in result:
                result = result.replace(placeholder, str(value))
                continue

            # Try exact case
            placeholder = f"[{key}]"
            if placeholder in result:
                result = result.replace(placeholder, str(value))

        return result
