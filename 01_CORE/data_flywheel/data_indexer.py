from __future__ import annotations

import json
from pathlib import Path


def index_data(index_path: Path, cleaned: dict) -> dict:
  index_path.parent.mkdir(parents=True, exist_ok=True)
  index = {}
  if index_path.exists():
    index = json.loads(index_path.read_text(encoding="utf-8"))

  index["latest"] = cleaned
  by_day = index.setdefault("by_day", {})
  day = (cleaned.get("timestamp") or "unknown").split("T")[0]
  by_day.setdefault(day, 0)
  by_day[day] += 1

  index_path.write_text(json.dumps(index, indent=2), encoding="utf-8")
  return index
