"""Knowledge base utilities for indexing and policy enforcement."""

from src.knowledge_base.index import KnowledgeBaseIndex
from src.knowledge_base.policy import classify_kb_path, is_agent_allowed_for_classification

__all__ = ["KnowledgeBaseIndex", "classify_kb_path", "is_agent_allowed_for_classification"]
