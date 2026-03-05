from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class DocumentTool:
  def __init__(self, root: str | Path) -> None:
    self.root = Path(root).resolve()

  def process_documents(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
    action_key = action.strip().lower()
    path = self._resolve(payload.get("path", ""))
    if action_key == "read_text":
      if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
      return {"path": str(path), "content": path.read_text(encoding="utf-8", errors="ignore")}
    if action_key == "write_text":
      content = str(payload.get("content", ""))
      path.parent.mkdir(parents=True, exist_ok=True)
      path.write_text(content, encoding="utf-8")
      return {"path": str(path), "bytes_written": len(content.encode('utf-8'))}
    if action_key == "read_json":
      if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
      return {"path": str(path), "data": json.loads(path.read_text(encoding="utf-8"))}
    if action_key == "write_json":
      data = payload.get("data", {})
      path.parent.mkdir(parents=True, exist_ok=True)
      path.write_text(json.dumps(data, indent=2), encoding="utf-8")
      return {"path": str(path), "ok": True}
    raise ValueError(f"Unsupported document action: {action}")

  def _resolve(self, value: str | Path) -> Path:
    path = Path(value)
    candidate = (self.root / path).resolve(strict=False) if not path.is_absolute() else path.resolve(strict=False)
    try:
      candidate.relative_to(self.root)
      return candidate
    except ValueError as exc:
      raise PermissionError(f"Path outside workspace root: {candidate}") from exc
