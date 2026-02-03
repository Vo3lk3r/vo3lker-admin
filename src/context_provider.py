import time
from pathlib import Path
from typing import Any

from src.config import settings
from src.logging_config import get_logger
from src.memory.federated_manager import get_federated_memory_manager
from src.memory.prefetcher import get_context_prefetcher
from src.ssot_csv import read_register

logger = get_logger(__name__)


_context_provider = None


def get_context_provider() -> "GlobalContextProvider":
    """Get the singleton instance of GlobalContextProvider."""
    global _context_provider
    if _context_provider is None:
        _context_provider = GlobalContextProvider()
    return _context_provider


class GlobalContextProvider:
    """
    Provides aggregated context from across the entire project and federated repositories.
    """

    def __init__(self, cache_ttl: int = 60):
        self.memory = get_federated_memory_manager()
        self.prefetcher = get_context_prefetcher()
        self._cache: dict[tuple[str, int], tuple[float, dict[str, Any]]] = {}
        self._cache_ttl = cache_ttl

    async def get_context(self, query: str, limit: int = 5) -> dict[str, Any]:
        """
        Gather context from memory, SSOT registers, knowledge mesh, and local knowledge base.
        Includes a short-lived cache to reduce latency for redundant requests.
        """
        cache_key = (query, limit)
        now = time.time()

        if cache_key in self._cache:
            timestamp, cached_result = self._cache[cache_key]
            if now - timestamp < self._cache_ttl:
                return cached_result
        context = {
            "memory": [],
            "knowledge_mesh": [],
            "knowledge_base": [],
            "registers": {},
            "environment": {
                "current_repo": str(settings.repo_root),
                "federated_repos": [str(p) for p in settings.federated_repos],
                "timestamp": Path().resolve().name,  # Placeholder for more info
            },
        }

        # 0. Knowledge Base (docs/knowledge_base) - Direct file search for relevant terms
        try:
            kb_root = settings.repo_root / "docs" / "knowledge_base"
            if kb_root.exists():
                relevant_files = []
                query_terms = set(query.lower().split())

                # Walk through kb_root to find relevant text files
                for p in kb_root.rglob("*"):
                    if p.is_file():
                        content = ""
                        if p.suffix in (".md", ".txt"):
                            content = p.read_text(encoding="utf-8", errors="ignore").lower()
                        elif p.suffix == ".docx":
                            try:
                                import docx

                                doc = docx.Document(p)
                                content = "\n".join([para.text for para in doc.paragraphs]).lower()
                            except Exception as e:
                                logger.debug(f"Failed to read docx {p}: {e}")
                        elif p.suffix == ".pdf":
                            try:
                                import pypdf

                                reader = pypdf.PdfReader(p)
                                content = "\n".join([page.extract_text() for page in reader.pages]).lower()
                            except Exception as e:
                                logger.debug(f"Failed to read pdf {p}: {e}")

                        if content:
                            # Simple relevance check: count keyword overlaps
                            overlap = sum(1 for term in query_terms if term in content)
                            if overlap > 0:
                                relevant_files.append((overlap, p, content))

                # Sort by overlap and take top 3
                relevant_files.sort(key=lambda x: x[0], reverse=True)
                for overlap, p, full_content in relevant_files[:3]:
                    # If file is too large, take first 2000 chars
                    content_to_send = full_content
                    if len(content_to_send) > 2000:
                        content_to_send = content_to_send[:2000] + "... [TRUNCATED]"

                    context["knowledge_base"].append(
                        {
                            "path": str(p.relative_to(settings.repo_root)),
                            "content": content_to_send,
                            "relevance": overlap,
                        }
                    )
        except Exception as e:
            logger.warning(f"Failed to fetch knowledge base context: {e}")

        # 1. Memory Context (Federated + Prefetched)
        try:
            # Check prefetcher first
            prefetched = self.prefetcher.get_prefetched_context(query)
            if prefetched:
                logger.info(f"PHASE 110: Using prefetched context for query: {query}")
                context["memory"] = [
                    {"content": c, "score": 1.0, "metadata": {"source": "prefetch"}} for c in prefetched
                ]
            else:
                mem_items = self.memory.search(query, limit=limit)
                context["memory"] = [
                    {"content": item.content, "score": item.score, "metadata": item.metadata} for item in mem_items
                ]
        except Exception as e:
            logger.warning(f"Failed to fetch memory context: {e}")

        # 2. Knowledge Mesh Context (Federated Intelligence)
        try:
            from src.agents.knowledge_mesh import get_knowledge_mesh_engine

            mesh_engine = get_knowledge_mesh_engine()
            mesh_nodes = await mesh_engine.query_mesh(query, min_confidence=0.6)
            context["knowledge_mesh"] = [
                {
                    "concept": node.concept,
                    "data": node.pattern_data,
                    "confidence": node.confidence,
                    "repo": node.source_repo,
                }
                for node in mesh_nodes[:limit]
            ]
        except Exception as e:
            logger.warning(f"Failed to fetch knowledge mesh context: {e}")

        # 3. SSOT Register Context (Local for now, could be extended)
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

        # Update cache
        self._cache[cache_key] = (now, context)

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
                parts.append(f"[{i + 1}] (Repo: {repo}, Score: {item['score']:.2f}): {item['content']}")

        # Knowledge Mesh
        if context["knowledge_mesh"]:
            parts.append("\nFederated Intelligence (Knowledge Mesh):")
            for i, node in enumerate(context["knowledge_mesh"]):
                repo = node.get("repo", "local")
                parts.append(
                    f"[{i + 1}] (Repo: {repo}, Confidence: {node['confidence']:.2f}): {node['concept']} - {str(node['data'])[:100]}..."
                )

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
