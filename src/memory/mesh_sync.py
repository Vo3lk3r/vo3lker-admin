"""
Federated Memory Mesh Sync - Phase 29/110.
Synchronizes kognitive insights and patterns across multiple local repositories.
"""

import json
import logging
import os
from pathlib import Path
from time import time

from src.memory.manager import get_memory_manager

logger = logging.getLogger("MemoryMeshSync")


class MemoryMeshSync:
    """
    Synchronizes memory fragments between different project instances.
    """

    def __init__(self, mesh_dir: str = "config/mesh_sync"):
        self.mesh_dir = Path(mesh_dir)
        self.mesh_dir.mkdir(parents=True, exist_ok=True)
        self.memory = get_memory_manager()
        self.instance_id = os.getenv("VO3LK3R_INSTANCE_ID", "default_node")

    async def export_meta_insights(self):
        """
        Exports high-level insights to the shared mesh directory.
        """
        try:
            # Search for meta-insights
            insights = self.memory.search("type: meta_insight", limit=50)
            if not insights:
                return

            export_data = []
            for item in insights:
                content = str(getattr(item, "content", "") or "")
                metadata = getattr(item, "metadata", {})
                if not content:
                    continue
                if not isinstance(metadata, dict):
                    metadata = {}
                export_data.append(
                    {
                        "content": content,
                        "metadata": metadata,
                        "origin": self.instance_id,
                        "exported_at": time(),
                    }
                )
            if not export_data:
                return

            export_file = self.mesh_dir / f"insights_{self.instance_id}.json"
            export_file.write_text(json.dumps(export_data, indent=2), encoding="utf-8")
            logger.info(f"Exported {len(export_data)} insights to mesh.")

        except Exception as e:
            logger.error(f"Failed to export mesh insights: {e}")

    async def import_mesh_insights(self):
        """
        Imports insights from other instances in the mesh.
        """
        try:
            imported_count = 0
            for mesh_file in self.mesh_dir.glob("insights_*.json"):
                if mesh_file.stem == f"insights_{self.instance_id}":
                    continue  # Skip own exports

                try:
                    data = json.loads(mesh_file.read_text(encoding="utf-8"))
                except Exception:
                    continue
                if not isinstance(data, list):
                    continue
                for item in data:
                    if not isinstance(item, dict):
                        continue
                    content = str(item.get("content", "") or "")
                    if not content:
                        continue
                    metadata = item.get("metadata", {})
                    if not isinstance(metadata, dict):
                        metadata = {}
                    origin = str(item.get("origin", "unknown") or "unknown")

                    # Check if already in memory (simple duplicate check)
                    existing = self.memory.search(content[:100], limit=1)
                    existing_content = str(getattr(existing[0], "content", "")) if existing else ""
                    if not existing or existing_content != content:
                        await self.memory.add(content=content, metadata={**metadata, "synced_from": origin})
                        imported_count += 1

            if imported_count > 0:
                logger.info(f"Imported {imported_count} new insights from mesh.")
        except Exception as e:
            logger.error(f"Failed to import mesh insights: {e}")
