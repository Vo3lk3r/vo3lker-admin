from __future__ import annotations

from pathlib import Path

from src.config import settings


def classify_kb_path(path: Path) -> str:
    """Classify a KB path using settings.kb_classification_map."""
    rel = str(path).replace("\\", "/").lower()
    for key, value in settings.kb_classification_map.items():
        if key == "default":
            continue
        key_norm = key.strip().lower().strip("/")
        if not key_norm:
            continue
        if f"/{key_norm}/" in f"/{rel}/":
            return value
    return settings.kb_classification_map.get("default", "public")


def is_agent_allowed_for_classification(agent_name: str | None, classification: str) -> bool:
    """Allow access based on classification and agent allow/deny lists."""
    agent_key = (agent_name or "").strip().lower()
    if agent_key in settings.kb_disabled_agents:
        return False
    if classification.lower() == "restricted":
        return agent_key in settings.kb_allowlist_agents
    return True
