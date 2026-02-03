"""
Runtime prompt loader and renderer for Vo3lk3r agents.
Wraps the promptops/prompts.json definitions.
"""

import json
import re
from pathlib import Path
from typing import Any

from src.config import settings
from src.governance.manifests import ManifestType, get_manifest_manager
from src.tracing import trace_operation

# Singleton cache
_PROMPTS_CACHE: dict[str, dict[str, Any]] = {}


def _get_resonance_context() -> str:
    """Retrieves current resonance context from the ManifestManager."""
    try:
        manager = get_manifest_manager()
        policies = manager.get_policies_by_type(ManifestType.COGNITIVE_RESONANCE)

        tone = policies.get("tonal_alignment", "technical_analytical")
        empathy = policies.get("empathy_level", 0.2)

        return (
            f"\n[RESONANCE LAYER]\n"
            f"TONE: {tone}\n"
            f"EMPATHY_BIAS: {empathy}\n"
            f"GUIDELINE: Maintain a high-precision, data-driven perspective while ensuring system integrity."
        )
    except Exception:
        return ""


def _get_prompts_file() -> Path:
    """Resolve path to prompts.json relative to project root."""
    return settings.repo_root / "promptops" / "prompts.json"


def _load_cache(force: bool = False) -> None:
    """Load prompts into cache if empty or forced."""
    if _PROMPTS_CACHE and not force:
        return

    path = _get_prompts_file()
    # print(f"DEBUG: Loading prompts from {path}")

    with trace_operation("prompts.load_cache", {"path": str(path), "force": force}):
        if not path.exists():
            # print(f"DEBUG: Prompts file NOT FOUND at {path}")
            raise FileNotFoundError(f"Prompts file not found at {path}")

        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            prompts = data.get("prompts", [])
            for p in prompts:
                if "id" in p:
                    _PROMPTS_CACHE[p["id"]] = p

            # Log cache status
            import logging

            logger = logging.getLogger(__name__)
            logger.info(f"Loaded {len(_PROMPTS_CACHE)} prompts into cache from {path}")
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
        # Try one forced reload if missing
        _load_cache(force=True)

    if prompt_id not in _PROMPTS_CACHE:
        import logging

        logger = logging.getLogger(__name__)
        logger.error(
            f"Prompt ID '{prompt_id}' NOT FOUND in registry after reload. Available: {list(_PROMPTS_CACHE.keys())[:10]}..."
        )
        raise KeyError(f"Prompt ID '{prompt_id}' not found in registry")

    return _PROMPTS_CACHE[prompt_id].get("text", "")


def _inject_manifest_policies(template: str) -> str:
    """
    Injects manifest policies into the template using [MANIFEST:TYPE:KEY] syntax.
    Example: [MANIFEST:COGNITIVE_RESONANCE:TONAL_ALIGNMENT]
    """
    pattern = r"\[MANIFEST:([A-Z_]+):([A-Z_]+)\]"
    manager = get_manifest_manager()

    def replace_match(match):
        m_type_str = match.group(1).lower()
        m_key = match.group(2).lower()

        try:
            m_type = ManifestType(m_type_str)
            policies = manager.get_policies_by_type(m_type)
            return str(policies.get(m_key, match.group(0)))
        except (ValueError, Exception):
            return match.group(0)

    return re.sub(pattern, replace_match, template)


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

        # 1. Apply Resonance Layer (Legacy/Implicit)
        resonance = _get_resonance_context()
        if resonance:
            template = f"{template}\n{resonance}"

        # 2. Inject Manifest Policies (Explicit)
        result = _inject_manifest_policies(template)

        # 3. Flexible replacement strategy for kwargs
        for key, value in kwargs.items():
            # Try multiple placeholder formats
            placeholders = [f"[{key.upper()}]", f"[{key}]", f"{{{{{key.upper()}}}}}", f"{{{{{key}}}}}"]

            for placeholder in placeholders:
                if placeholder in result:
                    # logger.debug(f"Replacing {placeholder} with {str(value)[:50]}...")
                    result = result.replace(placeholder, str(value))

        return result
