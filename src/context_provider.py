import time
from pathlib import Path
from typing import Any

from src.config import settings
from src.knowledge_base.index import KnowledgeBaseIndex
from src.knowledge_base.policy import classify_kb_path, is_agent_allowed_for_classification
from src.logging_config import get_logger
from src.memory.federated_manager import get_federated_memory_manager
from src.memory.prefetcher import get_context_prefetcher
from src.ssot_csv import read_register

logger = get_logger(__name__)


class GlobalContextProvider:
    """
    Provides aggregated context from across the entire project and federated repositories.
    """

    def __init__(self, cache_ttl: int = 60):
        self.memory = get_federated_memory_manager()
        self.prefetcher = get_context_prefetcher()
        self._cache: dict[tuple[str, int], tuple[float, dict[str, Any]]] = {}
        self._cache_ttl = cache_ttl

    async def get_context(self, query: str, limit: int = 5, agent_name: str | None = None) -> dict[str, Any]:
        """
        Gather context from memory, SSOT registers, knowledge mesh, and local knowledge base.
        Includes a short-lived cache to reduce latency for redundant requests.
        """
        agent_key = (agent_name or "").lower()
        policy_key = (
            agent_key,
            tuple(settings.kb_blocked_paths),
            tuple(settings.kb_allowlist_agents),
            tuple(settings.kb_disabled_agents),
            tuple(sorted(settings.kb_classification_map.items())),
            settings.kb_index_enabled,
            settings.kb_redact_pii,
            settings.kb_max_chars,
            settings.kb_max_file_bytes,
            settings.kb_max_pdf_pages,
            settings.kb_max_docx_paragraphs,
            settings.kb_store_redacted,
        )
        cache_key = (query, limit, policy_key)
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

        # 0. Knowledge Base (docs/knowledge_base) - Embeddings index or direct scan
        try:
            kb_root = settings.repo_root / "docs" / "knowledge_base"
            if kb_root.exists() and agent_key not in settings.kb_disabled_agents:
                index = KnowledgeBaseIndex()
                index.ensure_index()
                kb_hits = index.query(query, limit=3, agent_name=agent_name)
                for hit in kb_hits:
                    context["knowledge_base"].append(
                        {
                            "path": hit.path,
                            "content": hit.content,
                            "relevance": hit.relevance,
                            "classification": hit.classification,
                        }
                    )
                if context["knowledge_base"]:
                    logger.info(
                        "KB context selected: %s",
                        ", ".join([item["path"] for item in context["knowledge_base"]]),
                    )
                else:
                    # Fallback scan if index yields nothing
                    allowlist = set(settings.kb_allowlist_agents)
                    blocked = set(settings.kb_blocked_paths)
                    relevant_files = []
                    query_terms = set(query.lower().split())

                    for p in kb_root.rglob("*"):
                        if not p.is_file():
                            continue
                        if p.suffix.lower() not in (".md", ".txt", ".docx", ".pdf"):
                            continue
                        if p.stat().st_size > settings.kb_max_file_bytes:
                            continue

                        rel_path = str(p.relative_to(settings.repo_root)).lower()
                        is_blocked = any(f"/{part}/" in rel_path.replace("\\", "/") for part in blocked)
                        classification = classify_kb_path(p)
                        if (is_blocked or classification == "restricted") and agent_key not in allowlist:
                            continue
                        if not is_agent_allowed_for_classification(agent_name, classification):
                            continue

                        content = ""
                        raw_content = ""
                        if p.suffix.lower() in (".md", ".txt"):
                            raw_content = p.read_text(encoding="utf-8", errors="ignore")
                            content = raw_content.lower()
                        elif p.suffix.lower() == ".docx":
                            try:
                                import docx

                                doc = docx.Document(p)
                                paragraphs = doc.paragraphs[: settings.kb_max_docx_paragraphs]
                                raw_content = "\n".join([para.text for para in paragraphs])
                                content = raw_content.lower()
                            except Exception as e:
                                logger.debug(f"Failed to read docx {p}: {e}")
                        elif p.suffix.lower() == ".pdf":
                            try:
                                import pypdf

                                reader = pypdf.PdfReader(p)
                                pages = reader.pages[: settings.kb_max_pdf_pages]
                                raw_content = "\n".join([page.extract_text() or "" for page in pages])
                                content = raw_content.lower()
                            except Exception as e:
                                logger.debug(f"Failed to read pdf {p}: {e}")

                        if content:
                            overlap = sum(1 for term in query_terms if term in content)
                            if overlap > 0:
                                relevant_files.append((overlap, p, raw_content or content, classification))

                    relevant_files.sort(key=lambda x: x[0], reverse=True)
                    for overlap, p, full_content, classification in relevant_files[:3]:
                        from src.utils.pii_redaction import redact_text

                        content_to_send = full_content
                        if settings.kb_redact_pii:
                            content_to_send = redact_text(content_to_send)
                        if len(content_to_send) > settings.kb_max_chars:
                            content_to_send = content_to_send[: settings.kb_max_chars] + "... [TRUNCATED]"

                        context["knowledge_base"].append(
                            {
                                "path": str(p.relative_to(settings.repo_root)),
                                "content": content_to_send,
                                "relevance": overlap,
                                "classification": classification,
                            }
                        )
        except Exception as e:
            logger.warning(f"Failed to fetch knowledge base context: {e}")

        # 1. Memory Context (Federated + Prefetched)
        try:
            # Check prefetcher first - try agent name then query
            prefetched = None
            if agent_name:
                prefetched = self.prefetcher.get_prefetched_context(agent_name)

            if not prefetched:
                prefetched = self.prefetcher.get_prefetched_context(query)

            if prefetched:
                logger.info(f"PHASE 110: Using prefetched context for agent={agent_name} or query={query[:30]}...")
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
