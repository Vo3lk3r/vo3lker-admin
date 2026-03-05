from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()
CORE_DIR = ROOT / "01_CORE"
WORLD_DIR = CORE_DIR / "world_model"
SYSTEM_MAP_FILE = CORE_DIR / "system_map" / "system_map.json"
QUEUE_FILE = CORE_DIR / "queue" / "queue.json"
TRUST_FILE = CORE_DIR / "trust" / "trust.json"


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


def _ensure_under_root(path: Path) -> Path:
    resolved = path.resolve()
    if resolved != ROOT and ROOT not in resolved.parents:
        raise RuntimeError(f"Path outside sandbox root is not allowed: {resolved}")
    return resolved


def _read_json(path: Path, default: Any) -> Any:
    safe = _ensure_under_root(path)
    try:
        return json.loads(safe.read_text(encoding="utf-8"))
    except Exception:
        return default


class WorldStateEngine:
    """Builds a normalized world state from system/project/business sources."""

    def collect(self) -> dict[str, Any]:
        system_graph = _read_json(WORLD_DIR / "system_graph.json", {})
        project_graph = _read_json(WORLD_DIR / "project_graph.json", {})
        business_graph = _read_json(WORLD_DIR / "business_graph.json", {})
        world_graph = _read_json(WORLD_DIR / "world_graph.json", {})
        world_memory = _read_json(WORLD_DIR / "world_memory.json", {})

        system_map = _read_json(SYSTEM_MAP_FILE, {})
        queue = _read_json(QUEUE_FILE, [])
        trust = _read_json(TRUST_FILE, {})

        queue_size = len(queue) if isinstance(queue, list) else 0
        trust_score = float(trust.get("trust_score", 0.0)) if isinstance(trust, dict) else 0.0

        projects = project_graph.get("projects", []) if isinstance(project_graph, dict) else []
        avg_progress = 0.0
        if isinstance(projects, list) and projects:
            progresses = [float(p.get("progress", 0.0)) for p in projects if isinstance(p, dict)]
            avg_progress = sum(progresses) / len(progresses) if progresses else 0.0

        return {
            "generated_at": _now(),
            "system": {
                "system_graph": system_graph if isinstance(system_graph, dict) else {},
                "system_map_modules": len(system_map.get("modules", [])) if isinstance(system_map, dict) else 0,
                "queue_size": queue_size,
                "trust_score": trust_score,
            },
            "projects": {
                "graph": project_graph if isinstance(project_graph, dict) else {},
                "project_count": len(projects) if isinstance(projects, list) else 0,
                "average_progress": round(avg_progress, 4),
            },
            "business": {
                "graph": business_graph if isinstance(business_graph, dict) else {},
            },
            "world_graph": world_graph if isinstance(world_graph, dict) else {},
            "memory": world_memory if isinstance(world_memory, dict) else {},
        }
