from __future__ import annotations

import json
from pathlib import Path


def create_content_strategies(workspace_root: Path) -> dict:
  path = workspace_root / "01_CORE" / "strategy" / "content_feed.json"
  if not path.exists():
    return {"status": "missing", "briefs": {"briefs": []}}
  try:
    return json.loads(path.read_text(encoding="utf-8"))
  except json.JSONDecodeError:
    return {"status": "invalid", "briefs": {"briefs": []}}
