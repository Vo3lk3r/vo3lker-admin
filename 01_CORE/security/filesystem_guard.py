from __future__ import annotations

from pathlib import Path


class FilesystemGuard:
  def __init__(self, workspace_root: str | Path) -> None:
    self.workspace_root = Path(workspace_root).resolve()

  def filesystem_isolation(self, target_path: str | Path) -> tuple[bool, str]:
    target = Path(target_path).resolve(strict=False)
    try:
      target.relative_to(self.workspace_root)
      return True, "path_allowed"
    except ValueError:
      return False, f"path_outside_workspace:{target}"
