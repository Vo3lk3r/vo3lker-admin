"""
Phase 77: Swarm-based Autonomous Documentation Synthesis.
Automatically generates and updates documentation based on swarm activities.
"""

import json
import os
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import structlog

from src.llm_client import get_llm_client
from src.shared_state import get_shared_state_manager

logger = structlog.get_logger(__name__)


@dataclass
class DocFragment:
    swarm_id: str
    topic: str
    content: str
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    version: int = 1


class DocSynthesisEngine:
    """
    Engine for autonomous documentation synthesis across swarms (Enhanced Phase 124).
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self.state_manager = get_shared_state_manager()
        self.llm = get_llm_client()
        self.fragments: dict[str, list[DocFragment]] = {}
        self.docs_dir = Path("docs/agents")
        self.docs_dir.mkdir(parents=True, exist_ok=True)
        self._initialized = True
        logger.info("DocSynthesisEngine (Phase 124) initialized.")

    async def capture_insight(self, swarm_id: str, topic: str, insight_data: dict[str, Any]):
        """Capture and summarize a documentation fragment."""
        from src.prompts import render

        raw_content = json.dumps(insight_data, indent=2)

        # PHASE 124: LLM-based summarization
        system_prompt = render("doc_specialist_system")
        user_prompt = render("doc_insight_synthesis", swarm_id=swarm_id, topic=topic, data=raw_content)

        try:
            response = await self.llm.generate_async(system_prompt=system_prompt, user_prompt=user_prompt)
            summary = response["content"]
            content = f"### {topic}\n\n{summary}\n\n---\n"
        except Exception as e:
            logger.error(f"PHASE 124: LLM synthesis failed: {e}")
            content = f"### {topic} (Raw)\n\n```json\n{raw_content}\n```\n\n---\n"

        fragment = DocFragment(swarm_id, topic, content)

        if swarm_id not in self.fragments:
            self.fragments[swarm_id] = []
        self.fragments[swarm_id].append(fragment)

        # Persist to shared state
        await self.state_manager.set(
            f"docs:fragments:{swarm_id}:{topic}",
            {"content": content, "version": fragment.version, "timestamp": fragment.timestamp},
        )

    async def synthesize_agent_docs(self, agent_name: str, config: Any):
        """Synthesize technical documentation for an agent."""
        from src.prompts import render

        logger.info(f"PHASE 124: Starting documentation synthesis for {agent_name}...")
        system_prompt = render("swarm_architect_system")
        user_prompt = render(
            "doc_agent_page_generation",
            agent_name=agent_name,
            goal=getattr(config, "goal", "N/A"),
            agent_type=getattr(config, "agent_type", "N/A"),
        )

        try:
            logger.debug(f"PHASE 124: Requesting LLM synthesis for {agent_name}...")
            response = await self.llm.generate_async(system_prompt=system_prompt, user_prompt=user_prompt)
            doc_content = response["content"]

            file_path = self.docs_dir / f"{agent_name}.md"
            logger.debug(f"PHASE 124: Writing documentation to {file_path}")

            with open(file_path, "w", encoding="utf-8") as f:
                f.write(f"# Agent: {agent_name}\n\nGenerated: {datetime.now().isoformat()}\n\n")
                f.write(doc_content)
                f.flush()
                os.fsync(f.fileno())

            if file_path.exists():
                logger.info(f"PHASE 124: Synthesized documentation for agent '{agent_name}' at {file_path}")
            else:
                logger.error(f"PHASE 124: File {file_path} does not exist after write!")

        except Exception as e:
            logger.error(f"PHASE 124: Failed to synthesize agent docs for {agent_name}: {e}", exc_info=True)

    async def close(self) -> None:
        """Closes the documentation synthesis engine."""
        if hasattr(self, "llm"):
            await self.llm.close()
        logger.info("PHASE 124: DocSynthesisEngine closed.")

    async def synthesize_manual(self, swarm_id: str) -> str:
        """Synthesize all fragments for a swarm into a coherent manual."""
        from src.prompts import render

        if swarm_id not in self.fragments or not self.fragments[swarm_id]:
            return f"# Swarm Manual: {swarm_id}\n\nNo documentation fragments available yet."

        fragments_text = "\n".join([f.content for f in sorted(self.fragments[swarm_id], key=lambda x: x.timestamp)])

        system_prompt = render("lead_tech_writer_system")
        user_prompt = render("doc_swarm_manual_synthesis", swarm_id=swarm_id, fragments=fragments_text)

        try:
            response = await self.llm.generate_async(system_prompt=system_prompt, user_prompt=user_prompt)
            manual = response["content"]
            return f"# Swarm Manual: {swarm_id}\n\n{manual}"
        except Exception as e:
            logger.error(f"PHASE 124: LLM manual synthesis failed: {e}")
            return f"# Swarm Manual: {swarm_id}\n\n(Fallback: Concatenated fragments)\n\n" + fragments_text


def get_doc_synthesis_engine() -> DocSynthesisEngine:
    return DocSynthesisEngine()
