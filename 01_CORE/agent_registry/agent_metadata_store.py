from __future__ import annotations

import json
from pathlib import Path


def store_agent_metadata(path: Path, catalog: dict) -> dict:
  path.parent.mkdir(parents=True, exist_ok=True)
  path.write_text(json.dumps(catalog, indent=2), encoding="utf-8")
  return {"stored": True, "path": str(path), "count": catalog.get("count", 0)}
