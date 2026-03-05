from __future__ import annotations

from pathlib import Path
from typing import Any


class FilesystemTool:
  def __init__(self, root: str | Path) -> None:
    self.root = Path(root).resolve()

  def run_filesystem_operations(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
    target = self._resolve(payload.get("path", "."))
    action_key = action.strip().lower()
    if action_key == "list":
      if not target.exists() or not target.is_dir():
        raise FileNotFoundError(f"Directory not found: {target}")
      return {"items": [x.name for x in target.iterdir()]}
    if action_key == "read":
      if not target.exists() or not target.is_file():
        raise FileNotFoundError(f"File not found: {target}")
      return {"path": str(target), "content": target.read_text(encoding="utf-8", errors="ignore")}
    if action_key == "write":
      content = str(payload.get("content", ""))
      target.parent.mkdir(parents=True, exist_ok=True)
      target.write_text(content, encoding="utf-8")
      return {"path": str(target), "bytes_written": len(content.encode("utf-8"))}
    if action_key == "mkdir":
      target.mkdir(parents=True, exist_ok=True)
      return {"path": str(target), "created": True}
    if action_key == "exists":
      return {"path": str(target), "exists": target.exists()}
    raise ValueError(f"Unsupported filesystem action: {action}")

  def _resolve(self, value: str | Path) -> Path:
    path = Path(value)
    candidate = (self.root / path).resolve(strict=False) if not path.is_absolute() else path.resolve(strict=False)
    try:
      candidate.relative_to(self.root)
      return candidate
    except ValueError as exc:
      raise PermissionError(f"Path outside workspace root: {candidate}") from exc
