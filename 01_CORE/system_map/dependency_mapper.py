from __future__ import annotations

from pathlib import Path


def map_dependencies(modules: list[dict], root: Path) -> dict:
  module_names = {m["name"].lower(): m["name"] for m in modules}
  edges: list[dict] = []
  for module in modules:
    m_name = module["name"]
    m_path = root / module["path"]
    if not m_path.exists():
      continue
    for py in m_path.rglob("*.py"):
      try:
        text = py.read_text(encoding="utf-8", errors="ignore").lower()
      except OSError:
        continue
      for low_name, canonical in module_names.items():
        if canonical == m_name:
          continue
        token = f"{low_name}."
        if token in text:
          edges.append({"from": m_name, "to": canonical, "type": "import_hint"})
  uniq = {(e["from"], e["to"], e["type"]): e for e in edges}
  return {"dependencies": list(uniq.values()), "count": len(uniq)}
