from __future__ import annotations

from pathlib import Path


def update_knowledge_network(workspace_root: Path, cleaned: dict) -> dict:
  knowledge_doc = workspace_root / "01_CORE" / "knowledge_network" / "data" / "flywheel_updates.jsonl"
  knowledge_doc.parent.mkdir(parents=True, exist_ok=True)
  line = (
    "{"
    f"\"timestamp\":\"{cleaned.get('timestamp')}\","
    f"\"queue_items\":{cleaned.get('queue_items', 0)},"
    f"\"python_modules\":{cleaned.get('python_modules', 0)},"
    f"\"signal_quality\":\"{cleaned.get('signal_quality', 'low')}\""
    "}\n"
  )
  with knowledge_doc.open("a", encoding="utf-8") as handle:
    handle.write(line)
  return {"updated": True, "path": str(knowledge_doc)}
