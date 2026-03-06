from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class ModuleRecord:
  name: str
  path: str
  file_count: int
  python_files: int
  powershell_files: int
  submodules: list[str] = field(default_factory=list)
  tags: list[str] = field(default_factory=list)


class SystemScanner:
  def __init__(self, root: str | Path) -> None:
    self.root = Path(root).resolve()
    self.core_path = self.root / "01_CORE"

  def _iter_files(self, module_dir: Path):
    for item in module_dir.rglob("*"):
      try:
        if item.is_file():
          yield item
      except OSError:
        continue

  def scan_modules(self) -> list[ModuleRecord]:
    if not self.core_path.exists():
      return []
    modules: list[ModuleRecord] = []
    for module_dir in sorted([x for x in self.core_path.iterdir() if x.is_dir()], key=lambda x: x.name.lower()):
      files = list(self._iter_files(module_dir))
      py_files = [x for x in files if x.suffix.lower() == ".py"]
      ps_files = [x for x in files if x.suffix.lower() == ".ps1"]
      submodules = sorted(
        [
          str(x.relative_to(self.root)).replace("\\", "/")
          for x in module_dir.iterdir()
          if x.is_dir()
        ]
      )
      tags = self._guess_tags(module_dir.name.lower())
      modules.append(
        ModuleRecord(
          name=module_dir.name,
          path=str(module_dir.relative_to(self.root)).replace("\\", "/"),
          file_count=len(files),
          python_files=len(py_files),
          powershell_files=len(ps_files),
          submodules=submodules,
          tags=tags,
        )
      )
    return modules

  def to_dict(self, modules: list[ModuleRecord]) -> list[dict[str, Any]]:
    return [
      {
        "name": m.name,
        "path": m.path,
        "file_count": m.file_count,
        "python_files": m.python_files,
        "powershell_files": m.powershell_files,
        "submodules": m.submodules,
        "tags": m.tags,
      }
      for m in modules
    ]

  def _guess_tags(self, name: str) -> list[str]:
    tags: list[str] = []
    if "agent" in name:
      tags.append("agents")
    if any(x in name for x in ["orchestrator", "workflow", "planning"]):
      tags.append("orchestration")
    if any(x in name for x in ["memory", "context"]):
      tags.append("memory")
    if any(x in name for x in ["monitor", "report", "telemetry"]):
      tags.append("observability")
    if any(x in name for x in ["security", "trust", "guardian", "governor"]):
      tags.append("governance")
    return tags


def scan_system_modules(root: str | Path) -> dict:
  scanner = SystemScanner(root)
  modules = scanner.scan_modules()
  return {"modules": scanner.to_dict(modules), "count": len(modules)}
