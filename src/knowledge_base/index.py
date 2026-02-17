from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path

from src.config import settings
from src.logging_config import get_logger
from src.memory.vector_store import VectorStore
from src.utils.pii_redaction import redact_text

logger = get_logger(__name__)


@dataclass
class KBMatch:
    path: str
    content: str
    relevance: float
    classification: str


class KnowledgeBaseIndex:
    """Embeddings-backed index for docs/knowledge_base."""

    def __init__(self) -> None:
        self.kb_root = settings.repo_root / "docs" / "knowledge_base"
        self.index_dir = settings.kb_index_dir
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self.manifest_path = self.index_dir / "manifest.json"
        self.store = VectorStore(
            collection_name=settings.kb_index_collection,
            persist_dir=str(self.index_dir),
        )
        self._max_chunks = getattr(settings, "kb_index_max_chunks", 500)
        self._batch_size = getattr(settings, "kb_index_batch_size", 200)

    def ensure_index(self) -> None:
        """Index KB files if missing or outdated."""
        if not settings.kb_index_enabled or not self.kb_root.exists():
            return
        manifest = self._load_manifest()
        if settings.kb_index_rebuild:
            self.store.clear()
            manifest = {}
        updated_manifest: dict[str, dict[str, object]] = {}
        indexed_count = 0
        start = time.time()

        for p in sorted(self.kb_root.rglob("*")):
            if not p.is_file():
                continue
            if p.suffix.lower() not in (".md", ".txt", ".pdf", ".docx"):
                continue
            if indexed_count >= settings.kb_index_max_files:
                break

            rel_path = str(p.relative_to(settings.repo_root))
            mtime = p.stat().st_mtime
            size = p.stat().st_size
            prior = manifest.get(rel_path)
            if (
                prior
                and isinstance(prior, dict)
                and prior.get("mtime") == mtime
                and prior.get("size") == size
                and not settings.kb_index_rebuild
            ):
                updated_manifest[rel_path] = prior
                continue

            if size > settings.kb_max_file_bytes:
                logger.info(f"KB index skip (size): {rel_path} ({size} bytes)")
                continue

            # Delete old chunks if any
            if prior and isinstance(prior, dict):
                ids = prior.get("ids", [])
                if isinstance(ids, list) and ids:
                    self.store.delete([str(x) for x in ids])

            text = self._extract_text(p)
            if not text:
                continue

            chunks_acc: list[str] = []
            for idx, ch in enumerate(self._chunk_text(text)):
                if idx >= self._max_chunks:
                    break
                chunks_acc.append(ch)
            if not chunks_acc:
                continue

            indexed_count += 1

            total = len(chunks_acc)
            ids: list[str] = []
            classification = self._classify(rel_path)
            batch_size = self._positive_int(self._batch_size, default=1)
            for start_idx in range(0, total, batch_size):
                end_idx = min(total, start_idx + batch_size)
                batch = chunks_acc[start_idx:end_idx]
                to_store = [redact_text(c) if settings.kb_store_redacted else c for c in batch]
                metadatas = [
                    {
                        "path": rel_path,
                        "chunk_index": i,
                        "chunk_total": total,
                        "classification": classification,
                    }
                    for i in range(start_idx, end_idx)
                ]
                ids.extend(self.store.add_documents(to_store, metadatas=metadatas))
            updated_manifest[rel_path] = {
                "mtime": mtime,
                "size": size,
                "ids": ids,
                "chunks": total,
                "indexed_at": time.time(),
            }

        self._save_manifest(updated_manifest)
        duration = time.time() - start
        logger.info(f"KB index updated: {indexed_count} files in {duration:.2f}s")

    def query(self, query: str, limit: int, agent_name: str | None) -> list[KBMatch]:
        if not settings.kb_index_enabled or not self.kb_root.exists():
            return []
        if limit <= 0:
            return []
        if agent_name and agent_name.lower() in settings.kb_disabled_agents:
            return []

        results = self.store.query(query, n_results=max(limit * 3, 3))
        matches: list[KBMatch] = []
        for res in results:
            metadata_raw = getattr(res, "metadata", {}) or {}
            metadata = metadata_raw if isinstance(metadata_raw, dict) else {}
            classification = str(metadata.get("classification", "public"))
            if not self._agent_allowed(agent_name, classification):
                continue
            content_raw = getattr(res, "document", "")
            content = content_raw if isinstance(content_raw, str) else str(content_raw or "")
            if settings.kb_redact_pii:
                content = redact_text(content)
            if len(content) > settings.kb_max_chars:
                content = content[: settings.kb_max_chars] + "... [TRUNCATED]"
            distance = self._float_or_default(getattr(res, "distance", 0.0), default=0.0)
            matches.append(
                KBMatch(
                    path=str(metadata.get("path", "")),
                    content=content,
                    relevance=max(0.0, 1.0 - distance),
                    classification=classification,
                )
            )
            if len(matches) >= limit:
                break
        if matches or not query:
            return matches

        import re

        def words(s: str) -> list[str]:
            return re.findall(r"[a-zäöüß0-9]+", s.lower())

        q = words(query)
        stop = {"the", "is", "at", "which", "on", "a", "an", "and", "or", "for", "with", "in", "to", "of"}
        iq = [w for w in q if w not in stop] or q

        scored: list[tuple[float, KBMatch]] = []
        max_files = getattr(settings, "kb_keyword_fallback_max_files", 50)
        count = 0
        for p in sorted(self.kb_root.rglob("*")):
            if count >= max_files:
                break
            if not p.is_file():
                continue
            if p.suffix.lower() not in (".md", ".txt", ".pdf", ".docx"):
                continue
            text = self._extract_text(p)
            if not text:
                continue
            w = words(text)
            m = sum(1 for wq in iq if wq in w)
            if m == 0:
                continue
            content = text
            if settings.kb_redact_pii:
                content = redact_text(content)
            if len(content) > settings.kb_max_chars:
                content = content[: settings.kb_max_chars] + "... [TRUNCATED]"
            clsf = self._classify(str(p.relative_to(settings.repo_root)))
            if not self._agent_allowed(agent_name, clsf):
                continue
            rel = m / len(iq) if iq else 0.0
            scored.append(
                (
                    rel,
                    KBMatch(
                        path=str(p.relative_to(settings.repo_root)), content=content, relevance=rel, classification=clsf
                    ),
                )
            )
            count += 1

        scored.sort(key=lambda x: x[0], reverse=True)
        return [x[1] for x in scored[:limit]]

    def _extract_text(self, path: Path) -> str:
        suffix = path.suffix.lower()
        if suffix in (".md", ".txt"):
            return path.read_text(encoding="utf-8", errors="ignore")
        if suffix == ".docx":
            try:
                import docx

                doc = docx.Document(path)
                paragraphs = doc.paragraphs[: settings.kb_max_docx_paragraphs]
                return "\n".join([p.text for p in paragraphs])
            except Exception as e:
                logger.debug(f"KB docx read failed: {path}: {e}")
                return ""
        if suffix == ".pdf":
            try:
                import pypdf

                reader = pypdf.PdfReader(path)
                pages = reader.pages[: settings.kb_max_pdf_pages]
                return "\n".join([page.extract_text() or "" for page in pages])
            except Exception as e:
                logger.debug(f"KB pdf read failed: {path}: {e}")
                return ""
        return ""

    def _chunk_text(self, text: str):
        size = max(200, settings.kb_index_chunk_size)
        overlap = max(0, min(settings.kb_index_chunk_overlap, size - 1))
        start = 0
        while start < len(text):
            end = min(len(text), start + size)
            chunk = text[start:end].strip()
            if chunk:
                yield chunk
            start = end - overlap

    def _classify(self, rel_path: str) -> str:
        rel = rel_path.replace("\\", "/").lower()
        cls_map = settings.kb_classification_map if isinstance(settings.kb_classification_map, dict) else {}
        for key, value in cls_map.items():
            if key == "default":
                continue
            key_norm = key.strip().lower().strip("/")
            if not key_norm:
                continue
            if f"/{key_norm}/" in f"/{rel}/":
                return value
        return cls_map.get("default", "public")

    def _agent_allowed(self, agent_name: str | None, classification: str) -> bool:
        agent_key = (agent_name or "").lower()
        if agent_key in settings.kb_disabled_agents:
            return False
        if classification.lower() == "restricted":
            return agent_key in settings.kb_allowlist_agents
        return True

    def _load_manifest(self) -> dict[str, dict[str, object]]:
        if not self.manifest_path.exists():
            return {}
        try:
            data = json.loads(self.manifest_path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _save_manifest(self, manifest: dict[str, dict[str, object]]) -> None:
        try:
            self.manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        except Exception as e:
            logger.warning(f"KB index manifest write failed: {e}")

    @staticmethod
    def _float_or_default(value: object, default: float = 0.0) -> float:
        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    @staticmethod
    def _positive_int(value: object, default: int = 1) -> int:
        try:
            parsed = int(value)
            return parsed if parsed > 0 else default
        except (TypeError, ValueError):
            return default
