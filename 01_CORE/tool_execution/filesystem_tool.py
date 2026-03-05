from __future__ import annotations

from pathlib import Path


def manage_filesystem(workspace_root: Path, action: str, path: str, content: str = "") -> dict:
  target = (workspace_root / path).resolve()
  try:
    target.relative_to(workspace_root.resolve())
  except ValueError:
    return {"ok": False, "message": "path outside workspace blocked"}

  if action == "read":
    if not target.exists():
      return {"ok": False, "message": "file not found"}
    return {"ok": True, "content": target.read_text(encoding="utf-8", errors="ignore")}
  if action == "write":
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return {"ok": True, "written": len(content)}
  if action == "list":
    if not target.exists() or not target.is_dir():
      return {"ok": False, "message": "directory not found"}
    return {"ok": True, "entries": sorted([x.name for x in target.iterdir()])}
  return {"ok": False, "message": f"unsupported action: {action}"}
